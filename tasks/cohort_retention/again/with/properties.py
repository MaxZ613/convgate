"""Properties of a right answer, from spec.md. The kinds 1, 2 and 3 are those of BRIEF.md."""
import json
from datetime import date, datetime, timedelta

DAY = timedelta(days=1)
SECOND = timedelta(seconds=1)


# --- one output ---

def check(data, output):
    return _shape(data, output) or _weeks(data, output) or _counts(data, output) or _rates(output)


def _shape(data, output):
    # Kind 1. Output: a list of entries with these keys and types, and one retention entry per number in `days`, in order.
    if type(output) is not list:
        return "the output is not a list"
    for cohort in output:
        if type(cohort) is not dict or set(cohort) != {"week", "users", "retention"}:
            return "a cohort does not have the keys week, users and retention"
        if type(cohort["week"]) is not str or not _whole(cohort["users"]) or type(cohort["retention"]) is not list:
            return "a field of a cohort has the wrong type"
        for entry in cohort["retention"]:
            if type(entry) is not dict or set(entry) != {"day", "observed", "retained", "rate"}:
                return "a retention entry does not have the keys day, observed, retained and rate"
            if not all(_whole(entry[name]) for name in ("day", "observed", "retained")):
                return "day, observed or retained is not a whole number"
            if entry["rate"] is not None and not _whole(entry["rate"]):
                return "a rate is neither a whole number nor null"
        if [entry["day"] for entry in cohort["retention"]] != data["days"]:
            return "the days of a cohort are not those of the input"
    return None


def _weeks(data, output):
    # Kind 1. Cohorts: a cohort is named YYYY-MM-DD by the date of its Sunday.
    weeks = []
    for cohort in output:
        try:
            weeks.append(date.fromisoformat(cohort["week"]))
        except ValueError:
            return "a week is not a date"
        if weeks[-1].isoformat() != cohort["week"]:
            return "a week is not written YYYY-MM-DD"
        if weeks[-1].isoweekday() != 7:
            return f"{cohort['week']} is not a Sunday"
    # Kind 1. Output: in date order, with every week between the first and the last.
    if any(after - before != 7 * DAY for before, after in zip(weeks, weeks[1:])):
        return "two neighbouring cohorts are not a week apart"
    # Kind 1. Output: the first and the last cohort have a user.
    if output and not (output[0]["users"] and output[-1]["users"]):
        return "the first or the last cohort has no users"
    # Kind 1. Cohorts: a cohort's week holds an event, so it is no further from the events than a week and an offset.
    if weeks:
        times = [_utc(event["at"]) for event in data["events"]]
        if not times or weeks[0] < (min(times) - 8 * DAY).date() or weeks[-1] > (max(times) + DAY).date():
            return "a cohort lies outside the time of the events"
    return None


def _counts(data, output):
    # Kind 1. Output: retained users are among the observed ones, and those are among the users of the cohort.
    for cohort in output:
        for entry in cohort["retention"]:
            if not 0 <= entry["retained"] <= entry["observed"] <= cohort["users"]:
                return "not 0 <= retained <= observed <= users"
        # Kind 1. Day N: who is observed on a day is observed on every earlier day.
        observed = [entry["observed"] for entry in cohort["retention"]]
        if any(after > before for before, after in zip(observed, observed[1:])):
            return "more users are observed on a later day"
    # Kind 2. Activity: each user is in one cohort at most, and only with an event of an activity type.
    active = {event["user"] for event in data["events"] if event["type"] in data["activity_types"]}
    if sum(cohort["users"] for cohort in output) > len(active):
        return "the cohorts have more users than there are users with activity"
    return None


def _rates(output):
    entries = [entry for cohort in output for entry in cohort["retention"]]
    rated = [entry for entry in entries if entry["rate"] is not None]
    # Kind 1. Output: a rate is null only if nobody is observed.
    if any(entry["rate"] is None and entry["observed"] for entry in entries):
        return "a rate is null although users are observed"
    # Kind 1. Output: a share in basis points is from 0 to 10000.
    if any(not 0 <= entry["rate"] <= 10000 for entry in rated):
        return "a rate is not from 0 to 10000"
    # Kind 1. Output: a rate is rounded down, so it is never above the share it stands for.
    if any(entry["rate"] * entry["observed"] > entry["retained"] * 10000 for entry in rated):
        return "a rate is above the share of retained users"
    # Kind 1. Output: a rate is in basis points, so rounding never takes away half of it.
    if any(2 * entry["rate"] * entry["observed"] < entry["retained"] * 10000 for entry in rated):
        return "a rate is less than half the share of retained users"
    # Kind 1. Output: of two cohorts or days, the one with the larger share does not have the lower rate.
    pairs = {(entry["retained"], entry["observed"], entry["rate"]) for entry in rated if entry["observed"]}
    for retained, observed, rate in pairs:
        if any(retained * other_observed >= other_retained * observed and rate < other_rate
               for other_retained, other_observed, other_rate in pairs):
            return "a larger share has a lower rate"
    return None


# --- changed inputs ---

def changes(data, rng):
    made = [("same report", _same_report(data, rng)), _new_users(data, rng),
            rng.choice([_events_twice, _copied_users])(data, rng)]
    return [(name, changed) for name, changed in made if changed is not None and _fits(changed)]


def compare(name, data, output, changed, changed_output):
    if name == "same report":
        return _compare_same(output, changed_output)
    if name == "events twice":
        return _compare_twice(output, changed_output)
    kind, _, details = name.partition(": ")
    if kind == "new users":
        return _compare_new_users(json.loads(details), output, changed_output)
    return _compare_copied(json.loads(details), output, changed_output)


def _same_report(data, rng):
    """Adds what has no effect, moves the clock, writes the times with other offsets and changes the order."""
    changed, (active, closing, other) = _with_types(data)
    until = _utc(data["observed_until"])
    users, events = changed["users"], changed["events"]
    timed = [(event["user"], event["type"], _utc(event["at"])) for event in events]
    added = []
    for user in rng.sample(users, min(3, len(users))):
        added.append((user["id"], active, until + rng.choice([0, 0, 1, 5000]) * SECOND))
        added.append((user["id"], closing, until + rng.choice([0, 1, 5000]) * SECOND))
        added.append((user["id"], other, until - rng.randint(0, 20 * 86400) * SECOND))
    closed = [(user, at) for user, kind, at in timed if kind in changed["closing_types"]]
    for user, at in rng.sample(closed, min(3, len(closed))):
        added.append((user, active, at + rng.choice([0, 0, 1, 5000]) * SECOND))
        added.append((user, closing, at + rng.choice([0, 1, 90000, 900000]) * SECOND))
    first = {}
    for user, kind, at in timed:
        if kind in changed["activity_types"]:
            first[user] = min(at, first.get(user, at))
    later = [event for event in timed if event[1] in changed["activity_types"] and event[2] > first[event[0]]]
    added += rng.sample(later, min(2, len(later)))
    names = _new_ids(data, 2)
    users += [{"id": name, "utc_offset": rng.choice(data["users"])["utc_offset"] if data["users"] else "-03:30"}
              for name in names]
    at = rng.choice([at for _, _, at in timed] or [until]) - rng.randint(0, 9 * 86400) * SECOND
    added += [(names[0], closing, at), (names[0], active, at + rng.choice([0, 0, 1, 90000]) * SECOND)]

    offsets = [_minutes(user["utc_offset"]) for user in users]
    low, high = max(offsets) - 840, min(offsets) + 720
    move = rng.choice([max(low, high, key=abs), max(low, high, key=abs), rng.randint(low, high)])
    for user in users:
        user["utc_offset"] = _text(_minutes(user["utc_offset"]) - move)
    move = timedelta(minutes=move)
    changed["events"] = [_event(rng, user, kind, at + move) for user, kind, at in timed + added]
    changed["observed_until"] = _write(rng, until + move)
    for name in "users", "events", "activity_types", "closing_types":
        rng.shuffle(changed[name])
    return changed


def _compare_same(output, changed_output):
    # Kind 3. Input: the time is the written one minus its offset, the order means nothing, and the calendar is the user's
    # own, so times moved by some hours and user offsets moved back by as many leave every local time as it was.
    # Observation: activity and closing events at or after observed_until or a closing event have no effect.
    # Activity: other types, one more return at the time of a return, and users without activity have no effect.
    if output != changed_output:
        return "the report changed, though nothing was changed that counts"
    return None


def _new_users(data, rng):
    """Adds users whose observation ends on or next to the end of a day. The name says what each one adds."""
    changed, (active, closing, other) = _with_types(data)
    until, days = _utc(data["observed_until"]), data["days"]
    activity = [_utc(event["at"]) for event in data["events"] if event["type"] in data["activity_types"]]
    added = []
    for role, name in zip(("short", "full", "cut"), _new_ids(data, 3)):
        offset = timedelta(minutes=rng.choice([-720, -210, 345, 840, rng.randint(-24, 28) * 30]))
        near = rng.choice(activity or [until])
        possible = [day for day in days if near + (day + 9) * DAY <= until] or days[:1]
        last = 0 if role == "short" else rng.choice(possible)
        begins, ends = last * DAY, (last + 1) * DAY
        local = near + offset
        sunday = datetime(local.year, local.month, local.day) - local.isoweekday() % 7 * DAY
        place = rng.choice([timedelta(0), timedelta(0), 7 * DAY - SECOND, 7 * DAY - SECOND,
                            rng.randint(0, 7 * 86400 - 1) * SECOND])
        while sunday + place - offset + ends > until:
            sunday -= 7 * DAY
        start = sunday + place - offset

        returns, seen, back = [], [], []
        if role == "short":
            end = rng.choice([1, 40000, 86399]) * SECOND
            returns = rng.choice([[], [timedelta(0)]])
        elif role == "full":
            end = ends
            seen, back = [day for day in days if day <= last], [last]
            returns = rng.choice([[begins], [begins], [ends - SECOND], [ends - SECOND], [begins, ends - SECOND]])
        else:
            end = ends - SECOND
            seen = [day for day in days if day < last]
            returns = [begins] if last else []
            if seen:
                back = [rng.choice(seen)]
                returns.append((back[0] + 1) * DAY - SECOND)
        changed["users"].append({"id": name, "utc_offset": _text(offset // timedelta(minutes=1))})
        times = [(active, timedelta(0)), *((active, at) for at in returns), (closing, end), (active, end),
                 (closing, end + 2 * DAY), (other, -rng.randint(1, 8) * DAY)]
        changed["events"] += [_event(rng, name, kind, start + at) for kind, at in times]
        added.append({"week": sunday.date().isoformat(), "observed": seen, "retained": back})
    rng.shuffle(changed["events"])
    return "new users: " + json.dumps(added), changed


def _compare_new_users(added, output, changed_output):
    # Kind 3. Cohorts: a new user adds 1 to `users` of the week of the start, however short the observation.
    # Day N: the user adds 1 to `observed` on the days that end no later than the observation, and 1 to `retained` on the
    # one day with a return, from the moment it begins to just before it ends. All else stays.
    # Output: the list still runs over every week from the first cohort to the last. A week without users has rate null.
    before = {cohort["week"]: cohort for cohort in output}
    weeks = [*before, *(user["week"] for user in added)]
    if not changed_output or changed_output[0]["week"] != min(weeks) or changed_output[-1]["week"] != max(weeks):
        return "with new users, the report does not run from the first cohort to the last"
    for cohort in changed_output:
        old = before.get(cohort["week"])
        new = [user for user in added if user["week"] == cohort["week"]]
        if cohort["users"] != (old["users"] if old else 0) + len(new):
            return f"new users did not add {len(new)} to the users of {cohort['week']}"
        for i, entry in enumerate(cohort["retention"]):
            was = old["retention"][i] if old else {"observed": 0, "retained": 0, "rate": None}
            more = {name: sum(entry["day"] in user[name] for user in new) for name in ("observed", "retained")}
            for name in more:
                if entry[name] != was[name] + more[name]:
                    return f"new users did not add {more[name]} to {name} of {cohort['week']}, day {entry['day']}"
            if not more["observed"] and entry["rate"] != was["rate"]:
                return f"the rate of {cohort['week']}, day {entry['day']} changed without a new observed user"
    return None


def _events_twice(data, rng):
    """Every event once more, and day 0 among the days."""
    changed = _copy(data)
    changed["events"] += [dict(event) for event in data["events"]]
    rng.shuffle(changed["events"])
    if 0 not in data["days"] and len(data["days"]) < 20:
        changed["days"].insert(0, 0)
    return "events twice", changed


def _compare_twice(output, changed_output):
    # Kind 3. Input: equal events count each. Activity: of two at the start, one is a return. So everyone observed on day 0
    # is retained on it, and nothing else changes.
    if [(cohort["week"], cohort["users"]) for cohort in output] != [
            (cohort["week"], cohort["users"]) for cohort in changed_output]:
        return "the cohorts changed when every event was listed twice"
    for old, new in zip(output, changed_output):
        was = {entry["day"]: entry for entry in old["retention"]}
        for entry in new["retention"]:
            if entry["day"] == 0:
                if entry["retained"] != entry["observed"]:
                    return "with every event listed twice, not everyone observed on day 0 is retained"
                if 0 in was and entry["observed"] != was[0]["observed"]:
                    return "observed changed when every event was listed twice"
            elif entry != was[entry["day"]]:
                return "a later day changed when every event was listed twice"
    return None


def _copied_users(data, rng):
    """Every user two or three times, all times some weeks later or earlier, and other days beside some of the old ones."""
    changed = _copy(data)
    times = rng.choice([2, 3])
    if times * len(data["users"]) > 200 or times * len(data["events"]) > 1000:
        times = 1
    weeks = rng.choice([-1, 1]) * rng.randint(1, 60)
    names = iter(_new_ids(data, (times - 1) * len(data["users"])))
    for _ in range(times - 1):
        new = {user["id"]: next(names) for user in data["users"]}
        changed["users"] += [{**user, "id": new[user["id"]]} for user in data["users"]]
        changed["events"] += [{**event, "user": new[event["user"]]} for event in data["events"]]

    def moved(text):
        return (datetime.fromisoformat(text[:19]) + weeks * 7 * DAY).isoformat() + text[19:]

    changed["observed_until"] = moved(data["observed_until"])
    for event in changed["events"]:
        event["at"] = moved(event["at"])
    rng.shuffle(changed["users"])
    rng.shuffle(changed["events"])
    kept = rng.sample(data["days"], rng.randint(1, min(10, len(data["days"]))))
    changed["days"] = sorted({*kept, *rng.sample(range(0, 101), 2), rng.randint(0, 9)})
    return "copied users: " + json.dumps({"times": times, "weeks": weeks}), changed


def _compare_copied(how, output, changed_output):
    # Kind 3, a scale and a shift. Output: each count is a number of users, so it grows as they do, and a share stays.
    # Cohorts: whole weeks later, the cohorts are as many weeks later. Output: a day's entry depends on no other day.
    if len(output) != len(changed_output):
        return "the number of cohorts changed with copied users"
    for old, new in zip(output, changed_output):
        if date.fromisoformat(new["week"]) - date.fromisoformat(old["week"]) != how["weeks"] * 7 * DAY:
            return "the weeks did not move with the times"
        if new["users"] != how["times"] * old["users"]:
            return "users did not grow with the copies"
        was = {entry["day"]: entry for entry in old["retention"]}
        for entry in new["retention"]:
            if old := was.get(entry["day"]):
                if any(entry[name] != how["times"] * old[name] for name in ("observed", "retained")):
                    return "observed or retained did not grow with the copies"
                if entry["rate"] != old["rate"]:
                    return "a rate changed with copied users"
    return None


# --- helpers ---

def _whole(value):
    return type(value) is int or type(value) is float and value.is_integer()


def _copy(data):
    return json.loads(json.dumps(data))


def _with_types(data):
    """A copy of the input, and a type of each sort. A list without types gets one that no event has."""
    changed = _copy(data)
    used = {*data["activity_types"], *data["closing_types"], *(event["type"] for event in data["events"])}
    fresh = [name for name in (f"type{n}" for n in range(len(used) + 3)) if name not in used]
    for name in "activity_types", "closing_types":
        if not changed[name]:
            changed[name].append(fresh.pop())
    return changed, (changed["activity_types"][0], changed["closing_types"][-1], fresh.pop())


def _new_ids(data, count):
    used = {user["id"] for user in data["users"]}
    return [name for name in (f"new{n}" for n in range(len(used) + count)) if name not in used][:count]


def _minutes(text):
    size = int(text[1:3]) * 60 + int(text[4:])
    return -size if text[0] == "-" else size


def _text(minutes):
    return f"{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}"


def _utc(text):
    return datetime.fromisoformat(text[:19]) - timedelta(minutes=_minutes(text[19:]))


def _write(rng, at):
    offset = rng.choice([-720, -210, -30, 0, 345, 840, rng.randint(-24, 28) * 30])
    return (at + timedelta(minutes=offset)).isoformat() + _text(offset)


def _event(rng, user, kind, at):
    return {"user": user, "type": kind, "at": _write(rng, at)}


def _fits(data):
    """The sizes, the years and the 400 days that spec.md allows."""
    written = [data["observed_until"], *(event["at"] for event in data["events"])]
    times = [_utc(text) for text in written]
    return (len(data["users"]) <= 200 and len(data["events"]) <= 1000 and max(times) - min(times) <= 400 * DAY
            and all(2001 <= int(text[:4]) <= 2098 for text in written))
