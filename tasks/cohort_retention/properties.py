"""What must hold for any right retention report. No property works out a user's cohort, days or rate from `data`."""
import copy
import json
from datetime import date, datetime, timedelta

ONE_DAY = timedelta(days=1)
OFFSETS = [-720, -480, -210, -60, 0, 60, 330, 540, 840]


def minutes_of(text):
    size = int(text[1:3]) * 60 + int(text[4:6])
    return -size if text[0] == "-" else size


def moment(text):
    return datetime.fromisoformat(text[:19]) - timedelta(minutes=minutes_of(text[19:]))


def offset_text(minutes):
    return f"{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}"


def written(at, minutes):
    return (at + timedelta(minutes=minutes)).isoformat(timespec="seconds") + offset_text(minutes)


def whole(*values):
    return all(type(value) is int for value in values)


def check(data, output):
    if type(output) is not list:
        return "the report is not a list"
    previous = None
    for entry in output:
        # Kind 1, shape: the keys, and one entry per number in `days`, in the same order ("Output").
        if set(entry) != {"week", "users", "retention"} or not whole(entry["users"]):
            return "an entry does not have the right form"
        if any(set(cell) != {"day", "observed", "retained", "rate"} for cell in entry["retention"]):
            return "an entry of retention does not have the right keys"
        if [cell["day"] for cell in entry["retention"]] != data["days"]:
            return "retention does not have one entry per number in days, in the same order"
        # Kind 1, shape: "a cohort is named by the date of its Sunday".
        week = date.fromisoformat(entry["week"])
        if week.isoformat() != entry["week"] or week.isoweekday() != 7:
            return f"{entry['week']} is not a Sunday"
        # Kind 1, order: "in date order", "includes every week between them".
        if previous and week - previous != timedelta(days=7):
            return "the weeks do not follow one another"
        previous = week
        most = entry["users"]
        for cell in entry["retention"]:
            observed, retained, rate = cell["observed"], cell["retained"], cell["rate"]
            if not whole(observed, retained) or not (rate is None or whole(rate)):
                return "a count or a rate is not a whole number"
            # Kind 1, bounds: a retained user is observed, an observed one is in the cohort, and who is observed on a
            # day is observed on all earlier ones, as the end of the observation is the same.
            if not 0 <= retained <= observed <= most:
                return "more users are retained than observed, or more observed than on an earlier day or in the cohort"
            most = observed
            # Kind 1, shape: there is a rate where somebody is observed ("null if observed is 0").
            if observed and rate is None:
                return "a rate is missing although users are observed"
            # Kind 1, one bound: "rounded down", so never above the exact share. (No lower bound, that would pin it.)
            if rate is not None and not (0 <= rate <= 10000 and rate * observed <= retained * 10000):
                return "a rate is above the exact share"
    # Kind 1: "from the earliest cohort that has a user to the latest one".
    if output and not (output[0]["users"] > 0 and output[-1]["users"] > 0):
        return "the first or the last cohort has no users"
    # Kind 1, bound: only users with an event of an activity type can be in a cohort.
    active = {event["user"] for event in data["events"] if event["type"] in data["activity_types"]}
    if sum(entry["users"] for entry in output) > len(active):
        return "there are more users in cohorts than users with activity"
    return None


def changes(data, rng):
    made = [("same moments", rewritten(data, rng))]
    turned = other_calendar(data, rng)
    if turned:
        made.append(("other calendar", turned))
    joined = new_users(data, rng)
    if joined:
        made.append(joined)
    return made


def rewritten(data, rng):
    """The same moments written with other offsets, in another order, with events added that are ignored or no activity."""
    new = copy.deepcopy(data)
    until = moment(data["observed_until"])
    for event in new["events"]:
        event["at"] = written(moment(event["at"]), rng.choice(OFFSETS))
    new["observed_until"] = written(until, rng.choice(OFFSETS))
    first = min([until, *(moment(event["at"]) for event in data["events"])])
    kinds = data["activity_types"] + data["closing_types"]
    for user in rng.sample(data["users"], min(6, len(data["users"]))):
        if len(new["events"]) >= 990:
            break
        # At the end of the observation or after it: ignored, whatever the type
        late = until + rng.choice([timedelta(0), timedelta(seconds=1), ONE_DAY])
        if kinds and late - first < timedelta(days=398):
            new["events"].append({"user": user["id"], "type": rng.choice(kinds), "at": written(late, rng.choice(OFFSETS))})
        # In neither list: not activity and no closing
        early = first + rng.choice([timedelta(0), ONE_DAY])
        new["events"].append({"user": user["id"], "type": "other type", "at": written(early, rng.choice(OFFSETS))})
    rng.shuffle(new["events"])
    rng.shuffle(new["users"])
    rng.shuffle(new["activity_types"])
    rng.shuffle(new["closing_types"])
    return new


def other_calendar(data, rng):
    """All moments earlier and all users' clocks ahead by as much: every local time stays, so the report does too."""
    offsets = [minutes_of(user["utc_offset"]) for user in data["users"]]
    room = [m for m in range(-720, 841, 15) if m and all(-720 <= own + m <= 840 for own in offsets)]
    if not room:
        return None
    turn = rng.choice([room[0], room[-1], rng.choice(room)])
    new = copy.deepcopy(data)
    for user, own in zip(new["users"], offsets):
        user["utc_offset"] = offset_text(own + turn)
    for holder, key in [(new, "observed_until"), *((event, "at") for event in new["events"])]:
        at = moment(holder[key]) - timedelta(minutes=turn)
        holder[key] = written(at, rng.choice(OFFSETS))
    return new


def new_users(data, rng):
    """Users built from a chosen Sunday, a chosen last observed day and chosen days with a return. The name of the change
    says what was chosen: [week, last observed day, days with a return] for each."""
    if not data["activity_types"] or len(data["users"]) > 190 or len(data["events"]) > 900:
        return None
    new, until = copy.deepcopy(data), moment(data["observed_until"])
    times = [until, *(moment(event["at"]) for event in data["events"])]
    earliest = max(max(times) - timedelta(days=395), datetime(2001, 1, 3))
    chosen = []
    base = until - timedelta(days=until.isoweekday() % 7)
    base = datetime(base.year, base.month, base.day)
    for n in range(rng.randrange(3, 8)):
        own = rng.choice(OFFSETS)
        last = rng.choice([*data["days"], *(day - 1 for day in data["days"])])  # observed on the days up to this one
        sunday = base - timedelta(weeks=(last + 1) // 7 + rng.choice([1, 1, 2, 3]))
        into = rng.choice([timedelta(0), timedelta(days=7, seconds=-1), timedelta(seconds=rng.randrange(7 * 86400))])
        start = sunday + into - timedelta(minutes=own)
        if start < earliest:
            continue
        end = start + (last + 1) * ONE_DAY + rng.choice([timedelta(0), ONE_DAY - timedelta(seconds=1)])
        closing = data["closing_types"]
        if end > until or end <= start and not closing:
            continue
        if end == start:
            end += timedelta(seconds=1)
        if not closing:
            # Only `observed_until` ends it: put the start as far before it, and take the week the start then falls in
            start = until - (end - start)
            local = start + timedelta(minutes=own)
            sunday = datetime(local.year, local.month, local.day) - timedelta(days=local.isoweekday() % 7)
            if start < earliest:
                continue
            end = until
        back = [day for day in data["days"] if day <= last and rng.random() < 0.5]
        name = f"new {n}"
        events = [(rng.choice(data["activity_types"]), start)]
        for day in back:
            begins = start + day * ONE_DAY
            events.append((rng.choice(data["activity_types"]), begins + rng.choice([0, 0, 86399, 40000]) * timedelta(seconds=1)))
        if end - start > (last + 1) * ONE_DAY:  # back on the day that is cut short, which counts for nothing
            events.append((rng.choice(data["activity_types"]), end - timedelta(seconds=1)))
        if closing:
            events.append((rng.choice(closing), end))
            events.append((rng.choice(closing), end + timedelta(seconds=rng.choice([0, 1]))))
        events.append((rng.choice(data["activity_types"]), end))  # at the end, so ignored
        events.append(("other type", start - timedelta(seconds=1)))
        new["users"].append({"id": name, "utc_offset": offset_text(own)})
        for kind, at in events:
            new["events"].append({"user": name, "type": kind, "at": written(at, rng.choice(OFFSETS))})
        chosen.append([sunday.date().isoformat(), last, back])
    if not chosen:
        return None
    rng.shuffle(new["events"])
    return "new users " + json.dumps(chosen), new


def compare(name, data, output, changed, changed_output):
    # Kind 3, no effect: "The UTC time is the time written minus the offset", "`events` is in no particular order", "Events
    # at the end of observation or after it are ignored", "Events of all other types are not activity".
    if name == "same moments":
        return None if output == changed_output else "the report changes though every moment that counts is the same"
    # Kind 3, a shift: weeks are "on a calendar in the user's own offset", and all else depends on differences of times.
    if name == "other calendar":
        return None if output == changed_output else "the report changes though all local times stay the same"
    # Kind 3, items added: a user adds 1 to `users` of the week of the start, to `observed` up to the last observed day and
    # to `retained` on the days with a return ("Cohorts", "Day N"), and nothing else. Rates are not predicted.
    chosen = json.loads(name.removeprefix("new users "))
    old = {entry["week"]: entry for entry in output}
    now = {entry["week"]: entry for entry in changed_output}
    if not {*old, *(week for week, _, _ in chosen)} <= set(now):
        return "the cohort of an added user, or one from before, is missing"
    for week, entry in now.items():
        joined = [(last, back) for sunday, last, back in chosen if sunday == week]
        before = old.get(week)
        if entry["users"] != (before["users"] if before else 0) + len(joined):
            return f"added users change the size of cohort {week} wrongly"
        for i, cell in enumerate(entry["retention"]):
            was = before["retention"][i] if before else {"observed": 0, "retained": 0, "rate": None}
            observed = sum(cell["day"] <= last for last, _ in joined)
            retained = sum(cell["day"] in back for _, back in joined)
            if cell["observed"] != was["observed"] + observed:
                return f"added users change observed wrongly, cohort {week}, day {cell['day']}"
            if cell["retained"] != was["retained"] + retained:
                return f"added users change retained wrongly, cohort {week}, day {cell['day']}"
            if not observed and cell["rate"] != was["rate"]:
                return "a rate changes though its counts do not"
    return None
