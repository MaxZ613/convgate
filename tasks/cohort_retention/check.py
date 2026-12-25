"""The reference answer, and the check the graders use. Every input has exactly one right answer."""
from datetime import datetime, timedelta, timezone

DAY = timedelta(days=1)


def reference(data):
    until = datetime.fromisoformat(data["observed_until"])
    cohorts = {}  # {Sunday: [(times of the returns, start, end of observation) of each user]}
    for user in data["users"]:
        events = [(datetime.fromisoformat(event["at"]), event["type"])
                  for event in data["events"] if event["user"] == user["id"]]
        end = min([until] + [at for at, kind in events if kind in data["closing_types"]])
        activity = sorted(at for at, kind in events if kind in data["activity_types"] and at < end)
        if not activity:
            continue
        start, returns = activity[0], activity[1:]
        offset = datetime.strptime(user["utc_offset"], "%z").utcoffset()
        day = start.astimezone(timezone(offset)).date()
        sunday = day - timedelta(days=day.isoweekday() % 7)
        cohorts.setdefault(sunday, []).append((returns, start, end))

    answer = []
    sunday, last = min(cohorts, default=None), max(cohorts, default=None)
    while cohorts and sunday <= last:
        members = cohorts.get(sunday, [])
        retention = []
        for n in data["days"]:
            observed = [(returns, start) for returns, start, end in members if start + (n + 1) * DAY <= end]
            retained = [start for returns, start in observed
                        if any(start + n * DAY <= at < start + (n + 1) * DAY for at in returns)]
            rate = len(retained) * 10000 // len(observed) if observed else None
            retention.append({"day": n, "observed": len(observed), "retained": len(retained), "rate": rate})
        answer.append({"week": sunday.isoformat(), "users": len(members), "retention": retention})
        sunday += 7 * DAY
    return answer


def _same(got, want):
    """Equal as JSON. A whole number may be written 5 or 5.0; true is not a number."""
    if type(want) is list:
        return type(got) is list and len(got) == len(want) and all(map(_same, got, want))
    if type(want) is dict:
        return type(got) is dict and got.keys() == want.keys() and all(_same(got[name], want[name]) for name in want)
    if type(want) is int:
        return type(got) in (int, float) and got == want
    return type(got) is type(want) and got == want


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not list or len(output) != len(expected):
        return f"not a list of {len(expected)} cohorts"
    for i, (got, want) in enumerate(zip(output, expected)):
        if type(got) is not dict or got.keys() != want.keys():
            return f"cohort {i}: not an object with the keys {', '.join(want)}"
        for name in ("week", "users"):
            if not _same(got[name], want[name]):
                return f"cohort {i}: {name} is not {want[name]}"
        if type(got["retention"]) is not list or len(got["retention"]) != len(want["retention"]):
            return f"cohort {i}: retention is not a list of {len(want['retention'])} entries"
        for mine, right in zip(got["retention"], want["retention"]):
            if not _same(mine, right):
                return f"cohort {i}: the entry for day {right['day']} is not {right}"
    return None
