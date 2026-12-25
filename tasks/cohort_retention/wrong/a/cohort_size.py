"""Wrong: `users` counts only the users who are observed on at least one of the days."""
from datetime import datetime, timedelta

ONE_DAY = timedelta(hours=24)


def offset(text):
    size = timedelta(hours=int(text[1:3]), minutes=int(text[4:6]))
    return -size if text[0] == "-" else size


def utc(text):
    return datetime.strptime(text[:19], "%Y-%m-%dT%H:%M:%S") - offset(text[19:])


def cohort_of(start, user_offset):
    local = start + user_offset
    midnight = datetime(local.year, local.month, local.day)
    return midnight - timedelta(days=local.isoweekday() % 7)


def is_observed(user, day):
    return user["start"] + (day + 1) * ONE_DAY <= user["end"]


def is_retained(user, day):
    begins = user["start"] + day * ONE_DAY
    return is_observed(user, day) and any(begins <= at < begins + ONE_DAY for at in user["returns"])


def solve(data):
    until = utc(data["observed_until"])
    events = {user["id"]: [] for user in data["users"]}
    for event in data["events"]:
        events[event["user"]].append((utc(event["at"]), event["type"]))

    people = []
    for user in data["users"]:
        own = events[user["id"]]
        end = min([at for at, kind in own if kind in data["closing_types"]], default=until)
        end = min(end, until)
        start, *returns = sorted(at for at, kind in own if kind in data["activity_types"] and at < end) or [None]
        if start is not None:
            people.append({"start": start, "returns": returns, "end": end,
                           "week": cohort_of(start, offset(user["utc_offset"]))})

    report = []
    people.sort(key=lambda user: user["week"])
    week = people[0]["week"] if people else None
    while people and week <= people[-1]["week"]:
        cohort = [user for user in people if user["week"] == week]
        size = sum(any(is_observed(user, day) for day in data["days"]) for user in cohort)
        entry = {"week": week.strftime("%Y-%m-%d"), "users": size, "retention": []}
        for day in data["days"]:
            observed = sum(is_observed(user, day) for user in cohort)
            retained = sum(is_retained(user, day) for user in cohort)
            entry["retention"].append({"day": day, "observed": observed, "retained": retained,
                                       "rate": retained * 10000 // observed if observed else None})
        report.append(entry)
        week += timedelta(days=7)
    return report
