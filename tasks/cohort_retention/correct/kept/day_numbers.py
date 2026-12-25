"""Aware datetimes; every return becomes a day number, and counters are kept per cohort."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

ONE_DAY = timedelta(days=1)
ONE_WEEK = timedelta(weeks=1)


def zone(text):
    return datetime.strptime(text, "%z").tzinfo


def sunday_of(moment):
    day = moment.date()
    while day.strftime("%w") != "0":
        day -= ONE_DAY
    return day


def solve(data):
    activity, closing = set(data["activity_types"]), set(data["closing_types"])
    limit = datetime.fromisoformat(data["observed_until"])
    closed = {}
    moments = defaultdict(list)
    for event in data["events"]:
        at = datetime.fromisoformat(event["at"]).astimezone(timezone.utc)
        if event["type"] in closing:
            closed[event["user"]] = min(at, closed.get(event["user"], at))
        elif event["type"] in activity:
            moments[event["user"]].append(at)

    size, observed, retained = Counter(), Counter(), Counter()
    for user in data["users"]:
        end = min(limit, closed.get(user["id"], limit))
        times = [at for at in moments[user["id"]] if at < end]
        if not times:
            continue
        start = min(times)
        times.remove(start)
        returned_on = {(at - start) // ONE_DAY for at in times}
        full_days = (end - start) // ONE_DAY
        week = sunday_of(start.astimezone(zone(user["utc_offset"])))
        size[week] += 1
        for day in data["days"]:
            if day < full_days:
                observed[week, day] += 1
                retained[week, day] += day in returned_on

    if not size:
        return []
    first, last = min(size), max(size)
    weeks = [first + n * ONE_WEEK for n in range((last - first) // ONE_WEEK + 1)]
    return [
        {
            "week": str(week),
            "users": size[week],
            "retention": [
                {
                    "day": day,
                    "observed": observed[week, day],
                    "retained": retained[week, day],
                    "rate": 10000 * retained[week, day] // observed[week, day] if observed[week, day] else None,
                }
                for day in data["days"]
            ],
        }
        for week in weeks
    ]
