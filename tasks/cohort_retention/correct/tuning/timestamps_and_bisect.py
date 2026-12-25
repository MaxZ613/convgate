"""Unix timestamps throughout. Each user's activity is a sorted list, and bisect finds the first return in a day."""
from bisect import bisect_left
from collections import defaultdict
from datetime import date, datetime, timedelta

DAY = 86400


def solve(data):
    until = int(datetime.fromisoformat(data["observed_until"]).timestamp())
    activity_types, closing_types = set(data["activity_types"]), set(data["closing_types"])
    activity, closed = defaultdict(list), {}
    for event in data["events"]:
        at, user = int(datetime.fromisoformat(event["at"]).timestamp()), event["user"]
        if event["type"] in activity_types:
            activity[user].append(at)
        elif event["type"] in closing_types:
            closed[user] = min(at, closed.get(user, at))

    cohorts = defaultdict(list)
    for user in data["users"]:
        end = min(until, closed.get(user["id"], until))
        times = sorted(at for at in activity[user["id"]] if at < end)
        if times:
            sign = -1 if user["utc_offset"][0] == "-" else 1
            offset = sign * (int(user["utc_offset"][1:3]) * 60 + int(user["utc_offset"][4:6])) * 60
            days = (times[0] + offset) // DAY + 4  # 1970-01-01 was a Thursday, 4 days after a Sunday
            cohorts[days // 7].append((times, end))
    if not cohorts:
        return []

    def entry(members, day):
        observed = retained = 0
        for times, end in members:
            begin = times[0] + day * DAY
            if begin + DAY > end:
                continue
            observed += 1
            place = bisect_left(times, begin, 1)
            retained += place < len(times) and times[place] < begin + DAY
        return {"day": day, "observed": observed, "retained": retained,
                "rate": retained * 10000 // observed if observed else None}

    return [
        {"week": (date(1969, 12, 28) + timedelta(weeks=week)).isoformat(), "users": len(cohorts.get(week, [])),
         "retention": [entry(cohorts.get(week, []), day) for day in data["days"]]}
        for week in range(min(cohorts), max(cohorts) + 1)
    ]
