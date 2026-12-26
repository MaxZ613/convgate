"""Properties of a right report. Each comment gives the kind (1, 2 or 3) and the rule of the spec."""
from datetime import date, datetime, timedelta

DAY, SECOND = timedelta(days=1), timedelta(seconds=1)
LONGEST = timedelta(days=400)


def check(data, output):
    if type(output) is not list:
        return "not a list"
    until = _utc(data["observed_until"])
    times = [_utc(event["at"]) for event in data["events"] if event["type"] in data["activity_types"]]
    times = [at for at in times if at < until]
    active = {event["user"] for event in data["events"] if event["type"] in data["activity_types"]}

    weeks = []
    for cohort in output:
        # Kind 1, shape. Output: each entry has week, users and retention.
        if type(cohort) is not dict or set(cohort) != {"week", "users", "retention"}:
            return "a cohort without exactly the keys week, users and retention"
        if type(cohort["week"]) is not str or not _whole(cohort["users"]) or type(cohort["retention"]) is not list:
            return "a cohort with a value of the wrong type"
        try:
            weeks.append(date.fromisoformat(cohort["week"]))
        except ValueError:
            return f"{cohort['week']} is not a date"
        # Kind 1, shape. Cohorts: a cohort is named by the date of its Sunday, written YYYY-MM-DD.
        if weeks[-1].isoformat() != cohort["week"] or weeks[-1].weekday() != 6:
            return f"{cohort['week']} is not a Sunday written YYYY-MM-DD"
        # Kind 1, length and order. Output: one entry for each number in days, in the same order.
        if len(cohort["retention"]) != len(data["days"]):
            return f"{cohort['week']}: not one entry for each day"
        for entry, day in zip(cohort["retention"], data["days"]):
            if type(entry) is not dict or set(entry) != {"day", "observed", "retained", "rate"}:
                return f"{cohort['week']}: an entry without exactly the keys day, observed, retained and rate"
            if not _whole(entry["day"]) or entry["day"] != day:
                return f"{cohort['week']}: the entries are not those of days, in order"
            if not _whole(entry["observed"]) or not _whole(entry["retained"]):
                return f"{cohort['week']}, day {day}: a count is not a whole number"
            # Kind 1, bounds. Day N: only a user who is observed can be retained; observed users are users of the cohort.
            if not 0 <= entry["retained"] <= entry["observed"] <= cohort["users"]:
                return f"{cohort['week']}, day {day}: not 0 <= retained <= observed <= users"
            # Kind 1, bounds. Output: a rate is a share in basis points, and may be null only where nobody is observed.
            if entry["rate"] is None:
                if entry["observed"] > 0:
                    return f"{cohort['week']}, day {day}: no rate, though users are observed"
                continue
            if not _whole(entry["rate"]) or not 0 <= entry["rate"] <= 10000:
                return f"{cohort['week']}, day {day}: the rate is not a whole number from 0 to 10000"
            # Kind 1, bound. Output: the rate is rounded down, so it is never above the share.
            if entry["rate"] * entry["observed"] > 10000 * entry["retained"]:
                return f"{cohort['week']}, day {day}: the rate is above the share"
            # Kind 1, bound. Input: at most 200 users, so each one retained is at least 50 basis points.
            if entry["rate"] < 50 * entry["retained"]:
                return f"{cohort['week']}, day {day}: the rate is too low for {entry['retained']} retained of at most 200"
        # Kind 1, order. Day N: who is observed on a day is observed on every earlier day.
        seen = [entry["observed"] for entry in cohort["retention"]]
        if any(early < late for early, late in zip(seen, seen[1:])):
            return f"{cohort['week']}: more users observed on a later day"
        # Kind 1, bound. Day N: an observed day ends by observed_until, and no local week begins over 14 hours before UTC's.
        begins = datetime(weeks[-1].year, weeks[-1].month, weeks[-1].day) - timedelta(hours=14)
        for entry in cohort["retention"]:
            if entry["observed"] and begins + (entry["day"] + 1) * DAY > until:
                return f"{cohort['week']}, day {entry['day']}: observed, but the day can't be over by observed_until"

    # Kind 1, order and no repeats. Output: cohorts in date order, every week between the first and the last.
    if any(later - week != 7 * DAY for week, later in zip(weeks, weeks[1:])):
        return "the cohorts are not consecutive weeks"
    if output:
        # Kind 1, bound. Output: the list runs from a cohort that has a user to a cohort that has one.
        if output[0]["users"] < 1 or output[-1]["users"] < 1:
            return "the first or the last cohort has no users"
        # Kind 1, bounds. Cohorts: a week holds an activity event before observed_until, in some offset.
        if not times:
            return "cohorts without any activity"
        if weeks[0] < (min(times) - timedelta(hours=12)).date() - 6 * DAY:
            return "the first cohort is before all activity"
        if weeks[-1] > (max(times) + timedelta(hours=14)).date():
            return "the last cohort is after all activity"
    # Kind 2, bound on a total. Activity: a user without activity is in no cohort, and a user is in one at most.
    total = sum(cohort["users"] for cohort in output)
    if total > len(active):
        return "more users in cohorts than users with an activity event"
    # Kind 2, bound on a total. Activity: each user's start is no return, and a return lies in one day N at most.
    if sum(entry["retained"] for cohort in output for entry in cohort["retention"]) > len(times) - total:
        return "more retained than there are returns"
    # Kind 1, order. Output: the rate is a share rounded down, so a larger share never has a lower rate.
    rated = [entry for cohort in output for entry in cohort["retention"] if entry["rate"] is not None and entry["observed"]]
    for low in rated:
        for high in rated:
            if low["retained"] * high["observed"] <= high["retained"] * low["observed"] and low["rate"] > high["rate"]:
                return "a larger share has a lower rate"
    return None


def changes(data, rng):
    made = [_same(data, rng), _more_users(data, rng)]
    return [(name, changed) for name, changed in filter(None, made) if _allowed(changed)]


def compare(name, data, output, changed, changed_output):
    kind, *values = name.split()
    if kind == "same":
        # Kind 3, a shift, a new order and items without effect. All times move by whole weeks, and so do the names of the
        # weeks. Nothing else may change: see _same for the rule behind each part.
        want = [{**cohort, "week": _moved(cohort["week"], int(values[0]))} for cohort in output]
        return None if changed_output == want else "a change without effect, or a move by whole weeks, changed the report"
    if kind == "more":
        return _compare_more(values[0], output, changed_output)
    return None


def _compare_more(sunday, output, changed_output):
    rest = changed_output
    if sunday != "-":
        # Kind 3, items added. Cohorts and Output: two new users start in the first and the last second of an earlier week, so
        # the list now begins with that week, and the weeks up to the old first one are there without users.
        gap = (date.fromisoformat(output[0]["week"]) - date.fromisoformat(sunday)).days // 7 if output else 1
        added, rest = changed_output[:gap], changed_output[gap:]
        if len(added) != gap or added[0]["week"] != sunday or added[0]["users"] != 2:
            return f"two users were added to the week of {sunday}, and the list does not begin with it and them"
        if any(cohort["users"] for cohort in added[1:]):
            return "users in a week between the added users and the others"
        for cohort in added:
            for entry in cohort["retention"]:
                # Both close exactly 24 hours after their start, and one of them has a return in the last second before.
                counts = (2, 1) if cohort is added[0] and entry["day"] == 0 else (0, 0)
                if (entry["observed"], entry["retained"]) != counts:
                    return f"{cohort['week']}, day {entry['day']}: not {counts} observed and retained among the added users"
                if counts == (0, 0) and entry["rate"] is not None:
                    return f"{cohort['week']}, day {entry['day']}: a rate, though nobody is observed"
    if len(rest) != len(output):
        return "users added to the same weeks changed the number of weeks"
    for old, new in zip(output, rest):
        if new["week"] != old["week"] or new["users"] != old["users"]:
            return f"{old['week']}: not the users"
        for before, after in zip(old["retention"], new["retention"]):
            if after["observed"] != before["observed"] or after["retained"] != before["retained"]:
                return f"{old['week']}, day {before['day']}: not the observed and the same retained"
            if after["rate"] != before["rate"]:
                return f"{old['week']}, day {before['day']}: the rate was not the same"
    return None


def _same(data, rng):
    """The same report, but for the names of the weeks."""
    users = [dict(user) for user in data["users"]]
    until, lowest, highest = _range(data)
    events = [(event["user"], event["type"], _utc(event["at"])) for event in data["events"]]
    activity, closing = list(data["activity_types"]), list(data["closing_types"])
    room = max(0, 1000 - len(events))
    early = max(highest - LONGEST, lowest - timedelta(hours=rng.randint(0, 200)))
    latest = early + LONGEST
    neutral = _new_name({*activity, *closing, *(kind for _, kind, _ in events)}, "note")
    extra = []
    spans = _spans(data)

    # Observation: a closing event at observed_until ends the observation at the same moment, so observed_until can be later.
    if rng.random() < 0.5 and closing and len(users) <= room:
        extra += [(user["id"], rng.choice(closing), until) for user in users]
        until = min(latest, until + rng.randint(1, 20) * DAY)
        ends = {user["id"]: min(_end(data, user["id"]), extra[0][2]) for user in users}
    else:
        ends = {user["id"]: _end(data, user["id"]) for user in users}
    for user in rng.sample(users, min(len(users), 12)):
        name, end = user["id"], ends[user["id"]]
        after = min(latest, end + timedelta(minutes=rng.choice([0, 0, 1, 600, 3000])))
        # Observation: events at the end of observation or after it are ignored, closing ones too.
        if activity:
            extra.append((name, rng.choice(activity), after))
        if closing:
            extra.append((name, rng.choice(closing), after))
        # Activity: events of a type in neither list are not activity.
        extra.append((name, neutral, early))
        # Day N: a user with one return in a day is retained, and an exact copy of a return is another one in the same day.
        if name in spans:
            start = spans[name][1]
            extra += [event for event in events if event[0] == name and event[1] in activity and start < event[2] < end][:1]
    # Activity: a user whose events are all ignored or of other types has no activity, and is nowhere in the report.
    if len(users) < 198:
        offsets = [user["utc_offset"] for user in users] or ["+00:00"]
        idle, late = (_new_name({user["id"] for user in users}, name) for name in ("idle", "late"))
        users += [{"id": name, "utc_offset": rng.choice(offsets)} for name in (idle, late)]
        extra.append((idle, neutral, lowest))
        if activity:
            extra.append((late, rng.choice(activity), until))
            if closing:
                closed = lowest + rng.random() * (until - lowest) // SECOND * SECOND
                extra.append((idle, rng.choice(closing), closed))
                extra += [(idle, rng.choice(activity), at) for at in (closed, min(until, closed + timedelta(hours=30)))]
    events += extra[:room] if len(extra) <= room else []
    if len(extra) > room:
        until = _utc(data["observed_until"])

    # Cohorts: a calendar in the user's own offset reads the same if all times move one way and all offsets the other way.
    sizes = [_size(user["utc_offset"]) for user in users]
    first = max(sizes, default=timedelta(0)) - timedelta(hours=14)
    last = min(sizes, default=timedelta(0)) + timedelta(hours=12)
    shift = timedelta(0)
    if first <= last:
        steps = (last - first) // timedelta(minutes=15)
        shift = first + rng.choice([0, steps, rng.randint(0, steps)]) * timedelta(minutes=15)
        for user, size in zip(users, sizes):
            user["utc_offset"] = _offset(size - shift)
    # Input: the UTC time counts, not the offset it is written in, and users, events and types are in no order.
    for things in users, events, activity, closing:
        rng.shuffle(things)
    for weeks in rng.randint(-30, 30), 0:
        move = shift + timedelta(weeks=weeks)
        changed = {"observed_until": _write(until + move, rng), "activity_types": activity, "closing_types": closing,
                   "days": list(data["days"]), "users": users,
                   "events": [{"user": name, "type": kind, "at": _write(at + move, rng)} for name, kind, at in events]}
        if _allowed(changed):
            return f"same {weeks}", changed
    return None


def _more_users(data, rng):
    """Two users in an earlier week."""
    until, lowest, _ = _range(data)
    closing = list(data["closing_types"])
    if not closing:
        closing.append(_new_name({*data["activity_types"], *(event["type"] for event in data["events"])}, "left"))
    users, events = [dict(user) for user in data["users"]], [dict(event) for event in data["events"]]
    offsets = {user["id"]: user["utc_offset"] for user in users}
    names = set(offsets)

    def add(offset, *what):
        name = _new_name(names, f"n{len(names) + 1}")
        names.add(name)
        users.append({"id": name, "utc_offset": offset})
        events.extend({"user": name, "type": kind, "at": at} for kind, at in what)

    far = "-"
    if data["activity_types"]:
        before = lowest - rng.randint(3, 5) * 7 * DAY
        sunday = datetime(before.year, before.month, before.day) - timedelta(days=(before.weekday() + 1) % 7)
        kind = rng.choice(data["activity_types"])
        if sunday - 2 * DAY >= max(_range(data)[2] - LONGEST, datetime(2001, 1, 7)):
            far = sunday.date().isoformat()
            for into, more in ((timedelta(0), [DAY - SECOND]), (7 * DAY - SECOND, [])):
                offset = _offset(timedelta(minutes=30 * rng.randint(-24, 28)))
                start = sunday + into - _size(offset)
                add(offset, *[(kind, _write(start + later, rng)) for later in [timedelta(0), *more]],
                    (rng.choice(closing), _write(start + DAY, rng)))
    if len(users) == len(data["users"]):
        return None
    rng.shuffle(users)
    rng.shuffle(events)
    return f"more {far}", {**data, "closing_types": closing, "users": users, "events": events}


def _spans(data):
    """{user: (an event at the start, start, end of observation)}, to build changed inputs whose effect is known."""
    spans, ends = {}, {}
    for event in data["events"]:
        if event["type"] in data["activity_types"]:
            name, at = event["user"], _utc(event["at"])
            if name not in ends:
                ends[name] = _end(data, name)
            if at < ends[name] and (name not in spans or at < spans[name][1]):
                spans[name] = event, at, ends[name]
    return spans


def _end(data, name):
    closed = [_utc(event["at"]) for event in data["events"]
              if event["user"] == name and event["type"] in data["closing_types"]]
    return min([_utc(data["observed_until"]), *closed])


def _range(data):
    until = _utc(data["observed_until"])
    times = [until, *(_utc(event["at"]) for event in data["events"])]
    return until, min(times), max(times)


def _allowed(data):
    """Whether sizes, years and the distance between times are still those of the spec."""
    texts = [data["observed_until"], *(event["at"] for event in data["events"])]
    _, lowest, highest = _range(data)
    return (len(data["users"]) <= 200 and len(data["events"]) <= 1000 and highest - lowest <= LONGEST
            and all("2001" <= text[:4] <= "2098" for text in texts))


def _moved(week, weeks):
    return (date.fromisoformat(week) + timedelta(weeks=weeks)).isoformat()


def _whole(value):
    return type(value) is int or type(value) is float and value.is_integer()


def _new_name(taken, name):
    while name in taken:
        name += "_"
    return name


def _size(offset):
    size = timedelta(hours=int(offset[1:3]), minutes=int(offset[4:]))
    return -size if offset[0] == "-" else size


def _offset(size):
    minutes = size // timedelta(minutes=1)
    return f"{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}"


def _utc(text):
    return datetime.fromisoformat(text[:19]) - _size(text[19:])


def _write(at, rng):
    offset = _offset(timedelta(minutes=30 * rng.randint(-24, 28)))
    return (at + _size(offset)).isoformat() + offset
