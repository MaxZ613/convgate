"""What must hold for every right answer. No property works out the expected answer.

The kinds are those of the brief: 1 a fact about the output, 2 a total, 3 the effect of a known change.
"""
from datetime import date, datetime, timedelta

DAY = timedelta(days=1)
SECOND = timedelta(seconds=1)
SPAN = timedelta(days=400)
COUNTS = ("observed", "retained")


# ---- one output ----

def check(data, output):
    """Why this output can't be right, or None."""
    # Kind 1, shape: "A list of cohorts", "Each entry is ...".
    if type(output) is not list:
        return "not a list"
    for entry in output:
        if type(entry) is not dict or set(entry) != {"week", "users", "retention"}:
            return "a cohort is not an object with the keys week, users and retention"
        if type(entry["week"]) is not str or date.fromisoformat(entry["week"]).isoformat() != entry["week"]:
            return "a week is not written YYYY-MM-DD"
        if not _whole(entry["users"]) or type(entry["retention"]) is not list:
            return "users is not a whole number, or retention is not a list"
        for item in entry["retention"]:
            if type(item) is not dict or set(item) != {"day", "observed", "retained", "rate"}:
                return "an entry of retention does not have the keys day, observed, retained and rate"
            if not all(_whole(item[name]) for name in ("day", *COUNTS)):
                return "day, observed or retained is not a whole number"
            if item["rate"] is not None and not _whole(item["rate"]):
                return "a rate is neither a whole number nor null"
        # Kind 1, length and order: "one entry for each number in days, in the same order".
        if [item["day"] for item in entry["retention"]] != data["days"]:
            return "retention does not have one entry for each of days, in order"

    # Kind 1, names: "a cohort is named by the date of its Sunday".
    weeks = [date.fromisoformat(entry["week"]) for entry in output]
    if any(week.isoweekday() != 7 for week in weeks):
        return "a week is not named by a Sunday"
    # Kind 1, order and no gaps: "in date order", "includes every week between them".
    if any(later - earlier != 7 * DAY for earlier, later in zip(weeks, weeks[1:])):
        return "the weeks don't follow each other"
    # Kind 1: "from the earliest cohort that has a user to the latest one".
    if output and (output[0]["users"] < 1 or output[-1]["users"] < 1):
        return "the first or the last cohort has no user"

    for entry in output:
        before = entry["users"]
        for item in entry["retention"]:
            # Kind 1, bounds: the observed are among the cohort's users, and the retained among the observed.
            if not 0 <= item["retained"] <= item["observed"] <= entry["users"]:
                return f"{entry['week']}, day {item['day']}: not retained <= observed <= users"
            # Kind 1, bound: a user observed on a day is observed on every earlier day, as those end before it.
            if item["observed"] > before:
                return f"{entry['week']}, day {item['day']}: more users observed than on an earlier day"
            before = item["observed"]
            # Kind 1, shape: the rate "is null if observed is 0", so it is a number for a day with observed users.
            if item["rate"] is None:
                if item["observed"]:
                    return f"{entry['week']}, day {item['day']}: a rate is missing"
                continue
            # Kind 1, bounds: a share in basis points.
            if not 0 <= item["rate"] <= 10000:
                return f"{entry['week']}, day {item['day']}: the rate is not from 0 to 10000"
            # Kind 1, upper bound only: "rounded down", so never above the exact share.
            if item["rate"] * item["observed"] > item["retained"] * 10000:
                return f"{entry['week']}, day {item['day']}: the rate is above the exact share"
            # Kind 1, loose lower bound: one of at most 200 users is 50 basis points, and this asks for half of that.
            if item["retained"] and item["rate"] < 25:
                return f"{entry['week']}, day {item['day']}: the rate is too small for 200 users"

    kinds = set(data["activity_types"])
    active = [event for event in data["events"] if event["type"] in kinds]
    users = sum(entry["users"] for entry in output)
    # Kind 2, bound on a total: every user in a cohort has an activity event.
    if users > len({event["user"] for event in active}):
        return "more users in the cohorts than users with an event of an activity type"
    # Kind 2, bound on a total: each user's start is no return, and a return lies in one day only.
    if users + sum(item["retained"] for entry in output for item in entry["retention"]) > len(active):
        return "more starts and retained days than events of an activity type"
    # Kind 1, lower bound only: a cohort's Saturday is not before the earliest date of any activity event.
    if output:
        offsets = {user["id"]: _minutes(user["utc_offset"]) for user in data["users"]}
        earliest = min(_utc(event["at"]) + timedelta(minutes=offsets[event["user"]]) for event in active).date()
        if weeks[0] + 6 * DAY < earliest:
            return "the first week ends before any activity"
    return None


# ---- changed inputs ----

def changes(data, rng):
    """[(name, changed input)]. What `compare` needs to know of the change follows the name, after bars."""
    made = [_day_edges(data, rng)]
    made += [change(data, rng) for change in rng.sample([_ignored, _moved, _shifted, _until_edge, _repeated], 3)]
    return [change for change in made if change]


def _day_edges(data, rng):
    """New users, each in a week of its own, whose observation ends at or next to the end of a day N.

    whole: a return at the moment day N begins, observation ends at the moment day N ends.
    short: a return in day N, observation ends a second before day N does.
    after: a return at the moment day N ends, observation ends a second later.
    """
    if not data["activity_types"]:
        return None
    draft = _Draft(data, rng)
    closing = draft.closing_type()
    places = [0, 604799, rng.randrange(604800)]
    rng.shuffle(places)
    used, notes = set(), []
    for kind, place in zip(rng.sample(["whole", "short", "after"], 3), places):
        day, offset = rng.choice(data["days"]), _any_offset(rng)
        length = (day + 1) * DAY
        low, high = draft.high - SPAN, draft.until - length - SECOND
        if low > high:
            continue
        near = [at for at in draft.moments if low <= at <= high]
        around = rng.choice(near) if near else max(low, high - rng.randint(0, 20) * DAY)
        sunday = datetime.combine(around.date(), datetime.min.time())
        sunday -= sunday.isoweekday() % 7 * DAY
        options = [sunday + timedelta(weeks=n) for n in (0, -1, 1, -2, 2, -3, 3)]
        start = next((at for at in (week + timedelta(seconds=place, minutes=-offset) for week in options
                                    if week not in used) if low <= at <= high), None)
        if start is None:
            continue
        returned = {"whole": start + day * DAY, "short": start + day * DAY + rng.randrange(86399) * SECOND,
                    "after": start + length}[kind]
        end = start + length + {"whole": 0, "short": -1, "after": 1}[kind] * SECOND
        week = start + timedelta(minutes=offset, seconds=-place)
        if draft.user(offset, [(rng.choice(data["activity_types"]), start), (rng.choice(data["activity_types"]), returned),
                               (closing, end)]):
            used.add(week)
            notes.append(f"{kind},{week.date().isoformat()},{day}")
    return draft.done("|".join(["day edges", *notes])) if notes else None


def _until_edge(data, rng):
    """Two new users who never close: day N of one ends at observed_until, that of the other a second later."""
    if not data["activity_types"]:
        return None
    draft = _Draft(data, rng)
    day = rng.choice(data["days"])
    for late in (0, 1):
        start = draft.until - (day + 1) * DAY + late * SECOND
        kinds = [rng.choice(data["activity_types"]) for _ in range(2)]
        if not draft.user(_any_offset(rng), [(kinds[0], start), (kinds[1], start + day * DAY)]):
            return None
    return draft.done(f"until edge|{day}")


def _ignored(data, rng):
    """Events and users that must have no effect."""
    draft = _Draft(data, rng)
    closing = draft.closing_type()
    activity = data["activity_types"]
    listed = {*activity, *draft.data["closing_types"]}
    other = next(name for name in _names(rng.choice([*activity, "note"])) if name not in listed)
    ids = [user["id"] for user in data["users"]]
    closed = [event for event in data["events"] if event["type"] in data["closing_types"]]
    for user in rng.sample(ids, min(4, len(ids))):
        draft.event(user, other, rng.choice([draft.low - rng.randrange(90000) * SECOND, rng.choice(draft.moments)]))
        draft.event(user, closing, draft.until + rng.choice([0, 1, 90000]) * SECOND)
        if activity:
            draft.event(user, rng.choice(activity), draft.until + rng.choice([0, 0, 1, 90000]) * SECOND)
    for event in rng.sample(closed, min(4, len(closed))):
        at = _utc(event["at"])
        draft.event(event["user"], closing, at + rng.choice([1, 90000, 700000]) * SECOND)
        if activity:
            draft.event(event["user"], rng.choice(activity), at)
            draft.event(event["user"], rng.choice(activity), at + rng.choice([1, 40000, 90000, 200000]) * SECOND)
    at = min(rng.choice(draft.moments), draft.until - 3 * DAY)
    draft.user(_any_offset(rng), [])
    draft.user(_any_offset(rng), [(other, at)])
    if activity:
        draft.user(_any_offset(rng), [(closing, at), (activity[0], at), (activity[0], at + DAY)])
        draft.user(_any_offset(rng), [(activity[0], draft.until)])
    return draft.done("ignored")


def _moved(data, rng):
    """All moments go whole weeks on, less some minutes that every user's offset gains. Other offsets, other order."""
    own = [_minutes(user["utc_offset"]) for user in data["users"]]
    low, high = -720 - min(own, default=0), 840 - max(own, default=0)
    gain = rng.choice([low, high, rng.randint(low, high)])
    weeks = rng.choice([0, 1, rng.randint(-60, 60)])
    changed = _retimed(data, rng, timedelta(weeks=weeks, minutes=-gain), lambda text: _any_offset(rng))
    if changed is None:
        return None
    changed["users"] = [{"id": user["id"], "utc_offset": _text(_minutes(user["utc_offset"]) + gain)}
                        for user in data["users"]]
    for name in ("users", "events", "activity_types", "closing_types"):
        rng.shuffle(changed[name])
    return f"moved|{weeks}", changed


def _shifted(data, rng):
    """All moments go the same time on, and the users get other offsets."""
    by = timedelta(seconds=rng.choice([rng.randint(-86400, 86400), rng.randint(-604800, 604800)]))
    changed = _retimed(data, rng, by, _minutes)
    if changed is None:
        return None
    changed["users"] = [{"id": user["id"], "utc_offset": _text(_any_offset(rng))} for user in data["users"]]
    return "shifted", changed


def _repeated(data, rng):
    """Every event is there twice."""
    if not 0 < len(data["events"]) <= 500:
        return None
    events = [dict(event) for event in data["events"] * 2]
    rng.shuffle(events)
    return "repeated", {**data, "events": events}


# ---- the output before and after a change ----

def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    name, *notes = name.split("|")
    if name == "ignored":
        # Kind 3, no effect: "Events at the end of observation or after it are ignored", "Events of all other types are not
        # activity", "A user without activity ... appears nowhere in the report".
        return None if output == changed_output else "events and users without effect changed the report"
    if name == "moved":
        # Kind 3, shift: only UTC moments and the calendar in the user's own offset count, and events are in no order.
        # Every user's calendar shows the same as before, whole weeks later.
        later = [{**entry, "week": (date.fromisoformat(entry["week"]) + int(notes[0]) * 7 * DAY).isoformat()}
                 for entry in output]
        return None if later == changed_output else "moving clocks and offsets together changed more than the week names"
    if name == "shifted":
        # Kinds 2 and 3, shift: days are 24 hours from the start, so only the cohorts can change, not the totals.
        same = _totals(data, output) == _totals(data, changed_output)
        return None if same else "moving all times changed the totals over the cohorts"
    if name == "repeated":
        return _compare_repeated(output, changed_output)
    if name == "until edge":
        return _compare_until_edge(int(notes[0]), data, output, changed_output)
    return _compare_day_edges(notes, data, output, changed_output)


def _compare_repeated(output, changed_output):
    # Kind 3, items added: "each one counts as an event of its own", and of events sharing the earliest time "one of them
    # is the start and the others are not". So all who are observed on day 0 are now retained on it. The copy of a return
    # lies in the same day as the return, so nothing else changes.
    expected = [{**entry, "retention": [
        {**item, "retained": item["observed"], "rate": 10000} if item["day"] == 0 and item["observed"] else item
        for item in entry["retention"]]} for entry in output]
    return None if expected == changed_output else "having every event twice did not just retain everybody on day 0"


def _compare_until_edge(day, data, output, changed_output):
    # Kind 3, items added, on totals: "a day that ends at the very moment observation ends still does", so one new user is
    # observed up to day N and returns as it begins. The other is observed only on the days before N.
    users, before = _totals(data, output)
    users_after, after = _totals(data, changed_output)
    if users_after != users + 2:
        return "two new users did not add two to the cohorts"
    for n, old, new in zip(data["days"], before, after):
        if new != (old[0] + (2 if n < day else 1 if n == day else 0), old[1] + (n == day)):
            return f"day {n}: wrong effect of two users whose day {day} ends at observed_until or a second later"
    return None


def _compare_day_edges(notes, data, output, changed_output):
    # Kind 3, items added. The week: "Weeks run from Sunday to Saturday", in the user's own offset. Observed: "if the whole
    # of day N lies before the end". Retained: "The moment it begins is part of it and the moment it ends is not".
    # Weeks without users, new ones too, have the counts 0 and a rate of null.
    added = {}
    for note in notes:
        kind, week, day = note.split(",")
        added[week] = kind, int(day)
    old = {entry["week"]: entry for entry in output}
    new = {entry["week"]: entry for entry in changed_output}
    for week in sorted({*old, *new, *added}):
        was, now = (entries.get(week) or _empty(data, week) for entries in (old, new))
        if week not in added:
            if was != now:
                return f"{week}: changed by users of other weeks"
            continue
        kind, day = added[week]
        if now["users"] != was["users"] + 1:
            return f"{week}: a new user who starts in this week is not counted once"
        for one, two in zip(was["retention"], now["retention"]):
            observed = one["day"] < day or one["day"] == day and kind != "short"
            retained = one["day"] == day and kind == "whole"
            where = f"{week}, day {one['day']}, new user '{kind}' at day {day}"
            if not observed:
                if one != two:
                    return f"{where}: changed by a user who is not observed on it"
                continue
            if two["observed"] != one["observed"] + 1 or two["retained"] != one["retained"] + retained:
                return f"{where}: wrong effect on observed or retained"
            # A user more who is retained can't lower the rate, and one who is not can't raise it.
            if one["rate"] is not None and (two["rate"] < one["rate"] if retained else two["rate"] > one["rate"]):
                return f"{where}: the rate went the wrong way"
    return None


def _empty(data, week):
    return {"week": week, "users": 0,
            "retention": [{"day": day, "observed": 0, "retained": 0, "rate": None} for day in data["days"]]}


def _totals(data, output):
    """The number of users, and (observed, retained) for each day, over all cohorts."""
    return (sum(entry["users"] for entry in output),
            [tuple(sum(entry["retention"][i][name] for entry in output) for name in COUNTS)
             for i in range(len(data["days"]))])


# ---- helpers ----

class _Draft:
    """A copy of an input that takes new users and events as long as the input stays allowed."""

    def __init__(self, data, rng):
        self.rng = rng
        self.data = {name: list(value) if type(value) is list else value for name, value in data.items()}
        self.until = _utc(data["observed_until"])
        self.moments = [self.until, *(_utc(event["at"]) for event in data["events"])]
        self.low, self.high = min(self.moments), max(self.moments)
        self.ids = {user["id"] for user in data["users"]}

    def closing_type(self):
        """A closing type. If there is none, a name that no event has becomes one."""
        if not self.data["closing_types"]:
            taken = {*self.data["activity_types"], *(event["type"] for event in self.data["events"])}
            self.data["closing_types"].append(next(name for name in _names("gone") if name not in taken))
        return self.rng.choice(self.data["closing_types"])

    def add(self, user, pairs):
        """All of the events (type, moment), or none of them."""
        moments = [at for _, at in pairs]
        low, high = min([self.low, *moments]), max([self.high, *moments])
        texts = [_write(at, _any_offset(self.rng)) for at in moments]
        if high - low > SPAN or len(self.data["events"]) + len(pairs) > 1000 or None in texts:
            return False
        for (kind, _), text in zip(pairs, texts):
            place = self.rng.randint(0, len(self.data["events"]))
            self.data["events"].insert(place, {"user": user, "type": kind, "at": text})
        self.low, self.high = low, high
        return True

    def event(self, user, kind, at):
        return self.add(user, [(kind, at)])

    def user(self, offset, pairs):
        name = next(name for name in _names("new") if name not in self.ids)
        if len(self.data["users"]) >= 200 or not self.add(name, pairs):
            return False
        self.ids.add(name)
        self.data["users"].insert(self.rng.randint(0, len(self.data["users"])),
                                  {"id": name, "utc_offset": _text(offset)})
        return True

    def done(self, name):
        return name, self.data


def _names(stem):
    yield stem
    n = 2
    while True:
        yield f"{stem}{n}"
        n += 1


def _retimed(data, rng, by, offset_of):
    """The input with all moments moved, or None if one can't be written."""
    def move(text):
        return _write(_utc(text) + by, offset_of(text[19:]))

    changed = {name: list(value) if type(value) is list else value for name, value in data.items()}
    changed["observed_until"] = move(data["observed_until"])
    changed["events"] = [{**event, "at": move(event["at"])} for event in data["events"]]
    if None in (changed["observed_until"], *(event["at"] for event in changed["events"])):
        return None
    return changed


def _whole(value):
    return type(value) is int or type(value) is float and value.is_integer()


def _minutes(text):
    size = int(text[1:3]) * 60 + int(text[4:6])
    return -size if text[0] == "-" else size


def _text(offset):
    return f"{'-' if offset < 0 else '+'}{abs(offset) // 60:02}:{abs(offset) % 60:02}"


def _any_offset(rng):
    return rng.choice([-720, -300, -30, 0, 345, 840, rng.randint(-720, 840)])


def _utc(text):
    return datetime.fromisoformat(text[:19]) - timedelta(minutes=_minutes(text[19:]))


def _write(at, offset):
    """The moment written in this offset, or None if the spec does not allow its year."""
    local = at + timedelta(minutes=offset)
    return local.isoformat() + _text(offset) if 2001 <= local.year <= 2098 else None
