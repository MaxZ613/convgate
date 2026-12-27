"""What must hold for every right answer. The number in each comment is the kind of property."""
import json
from datetime import date, datetime, timedelta

DAY, WEEK, SPAN = timedelta(days=1), timedelta(days=7), timedelta(days=400)
OFFSETS = ["+00:00", "+01:00", "+03:30", "+05:45", "+09:00", "+12:00", "+14:00", "-00:30", "-02:00", "-05:00", "-09:30", "-12:00"]


class DoesNotFit(Exception):
    """The change would break a limit of the spec."""


# ---- one output ----

def check(data, output):
    # 1 (Output): a list of cohorts with these keys and types, and one entry for each of `days`, in the same order.
    if type(output) is not list:
        return "not a list"
    for cohort in output:
        if type(cohort) is not dict or set(cohort) != {"week", "users", "retention"}:
            return "a cohort without exactly the keys week, users and retention"
        if not _count(cohort["users"]) or type(cohort["retention"]) is not list:
            return "users is not a count, or retention is not a list"
        for entry in cohort["retention"]:
            if type(entry) is not dict or set(entry) != {"day", "observed", "retained", "rate"}:
                return "a retention entry without exactly the keys day, observed, retained and rate"
            if not all(_count(entry[name]) for name in ("day", "observed", "retained")):
                return "day, observed or retained is not a count"
            if entry["rate"] is not None and not _count(entry["rate"]):
                return "rate is neither null nor a whole number"
        if [entry["day"] for entry in cohort["retention"]] != data["days"]:
            return "the days of a cohort are not those of the input"

    # 1 (Cohorts): a cohort is named by the date of a Sunday.
    weeks = []
    for cohort in output:
        try:
            weeks.append(date.fromisoformat(cohort["week"]))
        except (TypeError, ValueError):
            return "week is not a date"
        if weeks[-1].isoformat() != cohort["week"] or weeks[-1].weekday() != 6:
            return f"{cohort['week']} is not a Sunday written YYYY-MM-DD"
    # 1 (Output): the weeks are in date order and none between the first and the last is missing.
    if any(later - earlier != WEEK for earlier, later in zip(weeks, weeks[1:])):
        return "the weeks do not follow each other"
    # 1 (Output): the first and the last cohort have a user.
    if output and not (output[0]["users"] and output[-1]["users"]):
        return "the first or the last cohort has no users"
    # 1 (Observation): no start is at `observed_until` or later, and offsets go up to +14:00.
    if weeks and weeks[-1] > (_utc(data["observed_until"]) + timedelta(hours=14)).date():
        return "a cohort begins after the end of observation"

    # 1 (Activity): only a user with an event of an activity type can be in a cohort, and in one only.
    able = {event["user"] for event in data["events"] if event["type"] in data["activity_types"]}
    if sum(cohort["users"] for cohort in output) > len(able):
        return "more users in cohorts than users with activity"

    for cohort in output:
        before = cohort["users"]
        for entry in cohort["retention"]:
            # 1 (Day N): a user observed on a day is in the cohort, and is observed on every earlier day too.
            if entry["observed"] > before:
                return f"more users observed on day {entry['day']} than on an earlier day or in the cohort"
            before = entry["observed"]
            # 1 (Day N): only a user observed on a day is retained on it.
            if entry["retained"] > entry["observed"]:
                return f"more users retained than observed on day {entry['day']}"
            # 1 (Output): there is no rate without observed users.
            if entry["rate"] is not None and not entry["observed"]:
                return "a rate where nobody is observed"
            # 1 (Output): null stands only for no observed users.
            if entry["rate"] is None and entry["observed"]:
                return "no rate where somebody is observed"
            # 1 (Output): a rate that is rounded down is never above the share it stands for.
            if entry["rate"] is not None and entry["rate"] * entry["observed"] > entry["retained"] * 10000:
                return f"the rate of day {entry['day']} is above retained / observed"
    return None


def _count(value):
    return type(value) in (int, float) and value >= 0 and value == int(value)


# ---- changed inputs ----

def changes(data, rng):
    made = []
    for change in (_added_users, _same_report, rng.choice([_moved, _moved, _other_clocks, _twice])):
        try:
            made.append(change(data, rng))
        except DoesNotFit:
            pass
    return made


def _same_report(data, rng):
    """Everything here is without effect: see `compare`."""
    new = _copy(data)
    until = _utc(data["observed_until"])
    times = [until] + [_utc(event["at"]) for event in data["events"]]
    low, high = max(times) - SPAN, min(times) + SPAN
    low, high = max(low, min(times) - 9 * DAY), max(times)
    high = min(low + SPAN, high + 9 * DAY)
    extra = []

    def add(user, kind, at):
        if kind is not None and low <= at <= high and len(data["events"]) + len(extra) < 1000:
            extra.append((user, kind, at))
            return True
        return False

    def later(at):
        return at + rng.choice([timedelta(0), timedelta(seconds=rng.randint(1, 5 * 86400))])

    active, closing = _listed(new, "activity_types"), _listed(new, "closing_types")
    unlisted = _unused(new, "other")
    own = {user["id"]: [] for user in data["users"]}
    for event in data["events"]:
        own[event["user"]].append((_utc(event["at"]), event["type"]))

    # An end by `observed_until` becomes an end by a closing event at the same moment.
    if closing and rng.random() < 0.5 and len(data["events"]) + len(own) <= 1000 and until < high:
        for user in own:
            extra.append((user, closing, until))
        new["observed_until"] = _stamp(min(high, until + timedelta(seconds=rng.randint(1, 5 * 86400))), "+00:00")

    for user, events in own.items():
        activity = [at for at, kind in events if kind in data["activity_types"]]
        closed = [at for at, kind in events if kind in data["closing_types"]]
        # Events of a type in neither list.
        if rng.random() < 0.4:
            near = rng.choice([at for at, _ in events] or [until])
            add(user, unlisted, near + timedelta(seconds=rng.randint(-8 * 86400, 8 * 86400)))
        # Events at the end of observation or after it.
        if rng.random() < 0.4:
            add(user, active, later(rng.choice(closed or [until])))
        if rng.random() < 0.4:
            add(user, closing, later(rng.choice(closed or [until])))
        # A second return at the time of a return.
        if activity and max(activity) > min(activity) and rng.random() < 0.5:
            add(user, active, rng.choice([at for at in activity if at > min(activity)]))

    # Users without activity.
    names = _new_ids(data, 3)
    for way, name in enumerate(names):
        new["users"].append({"id": name, "utc_offset": rng.choice(OFFSETS)})
        at = rng.choice(times)
        if way == 0:
            add(name, unlisted, at)
        elif way == 1:
            add(name, active, until) if new["observed_until"] == data["observed_until"] else None
        elif add(name, closing, at):
            add(name, active, at)
            add(name, active, later(at))

    # The same moments written with other offsets, and another order.
    new["observed_until"] = _rewritten(new["observed_until"], rng)
    new["events"] = [dict(event, at=_rewritten(event["at"], rng)) for event in new["events"]]
    new["events"] += [{"user": user, "type": kind, "at": _written(at, rng)} for user, kind, at in extra]
    for name in "events", "users", "activity_types", "closing_types":
        rng.shuffle(new[name])
    return "same report", new


def _added_users(data, rng):
    """Adds users who are built from the effect they have, which goes into the name of the change."""
    new = _copy(data)
    active, closing, unlisted = _listed(new, "activity_types"), _listed(new, "closing_types"), _unused(new, "other")
    if not active or not closing:
        raise DoesNotFit
    until = _utc(data["observed_until"])
    times = [until] + [_utc(event["at"]) for event in data["events"]]
    if rng.random() < 0.2:
        day, week, share = rng.choice(data["days"]), rng.randrange(0, 10), rng.choice([1, 3, 5, 7])
        plans = [(day, True, [day] if n < share else [], week) for n in range(8)]
    else:
        plans = []
        for _ in range(3):
            day, whole = rng.choice(data["days"]), rng.random() < 0.5
            seen = [n for n in data["days"] if n < day + whole]
            plans.append((day, whole, sorted(rng.sample(seen, min(len(seen), rng.randint(0, 2)))), rng.randrange(0, 10)))
    names, effects = _new_ids(data, len(plans)), []
    if len(names) < len(plans):
        raise DoesNotFit
    for name, (day, whole, back, week) in zip(names, plans):
        # The user ends with the end of `day`, or inside it.
        lasts = timedelta(days=day + 1) if whole else timedelta(days=day, seconds=rng.choice([86399, rng.randint(1, 86399)]))
        latest = until - lasts - timedelta(days=8)
        sunday = datetime(latest.year, latest.month, latest.day) - timedelta(days=latest.isoweekday() % 7) - week * WEEK
        second = rng.choice([0, 0, 7 * 86400 - 1, 7 * 86400 - 1, rng.randrange(7 * 86400)])
        offset = rng.choice(OFFSETS)
        start = sunday + timedelta(seconds=second) - _size(offset)
        end = start + lasts
        events = [(active, start), (closing, end), (unlisted, start - DAY)]
        events += [(active, start + timedelta(days=n, seconds=rng.choice([0, 86399, rng.randrange(86400)]))) for n in back]
        if not whole:
            events.append((active, max(start + timedelta(seconds=0 if day else 1), end - timedelta(seconds=1)))
                          if end - start > timedelta(seconds=1) else (unlisted, end))
        times += [at for _, at in events]
        new["users"].append({"id": name, "utc_offset": offset})
        new["events"] += [{"user": name, "type": kind, "at": _written(at, rng)} for kind, at in events]
        effects.append({"week": sunday.date().isoformat(), "back": back,
                        "observed": [n for n in data["days"] if n < day + whole]})
    if len(new["events"]) > 1000 or max(times) - min(times) > SPAN:
        raise DoesNotFit
    rng.shuffle(new["events"])
    rng.shuffle(new["users"])
    return "added users " + json.dumps(effects), new


def _moved(data, rng):
    """All times move by whole weeks and a part that every user's own offset makes up for. `days` changes too."""
    new = _copy(data)
    sizes = [_size(user["utc_offset"]) // timedelta(minutes=1) for user in data["users"]]
    part = rng.randint(-12 * 60 - min(sizes, default=0), 14 * 60 - max(sizes, default=0))
    weeks = rng.choice([-1, 1]) * rng.randint(1, 60)
    _move(new, weeks * WEEK - timedelta(minutes=part))
    for user, size in zip(new["users"], sizes):
        user["utc_offset"] = _offset(size + part)
    kept = rng.sample(data["days"], rng.randint(1, len(data["days"])))
    new["days"] = sorted({*kept, *rng.sample(range(0, 101), rng.randint(0, min(3, 20 - len(kept))))})
    return f"moved by weeks {weeks}", new


def _other_clocks(data, rng):
    """All times move by the same amount, and users get other offsets."""
    new = _copy(data)
    _move(new, timedelta(seconds=rng.randint(-3 * 86400, 3 * 86400)))
    for user in new["users"]:
        user["utc_offset"] = rng.choice(OFFSETS)
    return "other clocks", new


def _twice(data, rng):
    """Every event is there twice."""
    new = _copy(data)
    if len(data["events"]) > 500:
        raise DoesNotFit
    new["events"] += [dict(event) for event in data["events"]]
    rng.shuffle(new["events"])
    return "every event twice", new


# ---- two outputs ----

def compare(name, data, output, changed, changed_output):
    if name == "same report":
        # 3 (Input, Observation, Activity): these have no effect: the offset a moment is written with, the order of events,
        # users and types, events of other types, events at or after the end of observation, a further return at the time of
        # a return, users without activity, and whether the same end comes from `observed_until` or from a closing event.
        return None if output == changed_output else "the report changed although nothing that counts did"

    if name.startswith("moved by weeks "):
        # 3 (Cohorts, Day N): a move of all times by whole weeks moves the cohorts by as many. A move that the users' own
        # offsets make up for leaves the calendar as it was. The entry of a day does not depend on the other days.
        move = int(name.rsplit(" ", 1)[1]) * WEEK
        if len(output) != len(changed_output):
            return "the number of cohorts changed with a move in time"
        for old, new in zip(output, changed_output):
            if date.fromisoformat(old["week"]) + move != date.fromisoformat(new["week"]) or old["users"] != new["users"]:
                return "a cohort did not move with its users"
            entries = {entry["day"]: entry for entry in old["retention"]}
            if any(entries.get(entry["day"], entry) != entry for entry in new["retention"]):
                return "the entry of a day changed with a move in time or with the other days"
        return None

    if name == "other clocks":
        # 2 (Cohorts, Day N): days are counted from the start, not on a calendar, so a move of all times and other own
        # offsets only spread the users over other weeks. The totals over all weeks stay.
        return None if _totals(output) == _totals(changed_output) else "totals changed with the clocks"

    if name == "every event twice":
        # 3 (Activity, Day N): the second event at the start is a return at the moment day 0 begins, so whoever is observed
        # on day 0 is retained on it. Other days had these times already, and starts and ends stay.
        if [(old["week"], old["users"]) for old in output] != [(new["week"], new["users"]) for new in changed_output]:
            return "cohorts changed with a second copy of each event"
        for old, new in zip(output, changed_output):
            for one, two in zip(old["retention"], new["retention"]):
                if one["observed"] != two["observed"]:
                    return "observed changed with a second copy of each event"
                if one["day"] and one != two:
                    return "a later day changed with a second copy of each event"
                if not one["day"] and two["retained"] != two["observed"]:
                    return "a second event at the start is not a return on day 0"
        return None

    # 3 (Cohorts, Day N): an added user counts once in `users` of the week the start was put in, once in `observed` of each
    # day that was whole before the end, and once in `retained` of each such day that got a return. Nothing else changes.
    added = json.loads(name.removeprefix("added users "))
    old, new = ({cohort["week"]: cohort for cohort in report} for report in (output, changed_output))
    if not {*old, *(effect["week"] for effect in added)} <= set(new):
        return "a cohort is missing after users were added"
    if min(new) != min([*old, *(effect["week"] for effect in added)]) or max(new) != max([*old, *(e["week"] for e in added)]):
        return "the report has weeks before the first or after the last cohort"
    for week, cohort in new.items():
        mine = [effect for effect in added if effect["week"] == week]
        before = old.get(week, {"users": 0, "retention": [{"observed": 0, "retained": 0, "rate": None} for _ in data["days"]]})
        if cohort["users"] != before["users"] + len(mine):
            return f"users of {week} did not grow by the {len(mine)} added"
        for was, now in zip(before["retention"], cohort["retention"]):
            day = now["day"]
            observed, back = (sum(day in effect[key] for effect in mine) for key in ("observed", "back"))
            if now["observed"] != was["observed"] + observed:
                return f"observed of {week}, day {day} did not grow by {observed}"
            if now["retained"] != was["retained"] + back:
                return f"retained of {week}, day {day} did not grow by {back}"
            # 3 (Output): the rate stays if nobody was added to the day.
            if not observed and now["rate"] != was["rate"]:
                return f"the rate of {week}, day {day} changed although nobody was added to it"
            # 3 (Output): the rate can't fall if all added users are retained, nor rise if none is.
            if observed and was["rate"] is not None:
                if back == observed and now["rate"] < was["rate"] or not back and now["rate"] > was["rate"]:
                    return f"the rate of {week}, day {day} went the wrong way"
            # 3 (Output): where nobody was observed, one added user makes the rate all or nothing, and each of eight added
            # users who is retained makes an eighth, which is 1250 basis points.
            if observed in (1, 8) and not was["observed"] and now["rate"] != back * (10000 if observed == 1 else 1250):
                return f"the rate of {week}, day {day} is not the share of the added users"
    return None


def _totals(report):
    days = {}
    for cohort in report:
        for entry in cohort["retention"]:
            observed, retained = days.get(entry["day"], (0, 0))
            days[entry["day"]] = observed + entry["observed"], retained + entry["retained"]
    return sum(cohort["users"] for cohort in report), days


# ---- helpers ----

def _copy(data):
    return json.loads(json.dumps(data))


def _size(offset):
    size = timedelta(hours=int(offset[1:3]), minutes=int(offset[4:]))
    return -size if offset[0] == "-" else size


def _offset(minutes):
    return f"{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}"


def _utc(text):
    return datetime.fromisoformat(text[:19]) - _size(text[19:])


def _stamp(at, offset):
    local = at + _size(offset)
    if not 2001 <= local.year <= 2098:
        raise DoesNotFit
    return local.isoformat() + offset


def _written(at, rng):
    return _stamp(at, rng.choice(OFFSETS))


def _rewritten(text, rng):
    return _written(_utc(text), rng)


def _move(data, by):
    data["observed_until"] = _stamp(_utc(data["observed_until"]) + by, data["observed_until"][19:])
    for event in data["events"]:
        event["at"] = _stamp(_utc(event["at"]) + by, event["at"][19:])


def _unused(data, name):
    used = {*data["activity_types"], *data["closing_types"], *(event["type"] for event in data["events"])}
    while name in used:
        name += "_"
    return name


def _listed(data, name):
    """A type of the list. An empty list first gets a type that no event has."""
    if not data[name]:
        data[name].append(_unused(data, "new_" + name))
    return data[name][-1]


def _new_ids(data, n):
    used, names = {user["id"] for user in data["users"]}, []
    number = len(used)
    while len(names) < min(n, 200 - len(used)):
        number += 1
        if f"u{number}" not in used:
            names.append(f"u{number}")
    return names
