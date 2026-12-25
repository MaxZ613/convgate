"""Few cohorts with several users each, whose events sit on the edges of the spec: the first and last second of a week in the
user's own offset, of a day N, and of the observation; closings, equal events, other types and mixed offsets throughout."""
from datetime import datetime, timedelta

DAY = 86400
OFFSETS = [-720, -660, -570, -480, -300, -210, -60, 0, 0, 30, 60, 120, 330, 345, 540, 780, 840]


def offset_text(minutes):
    return f"{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}"


def written(moment, minutes):
    """A UTC moment as it is written by a machine with this offset."""
    return (moment + timedelta(minutes=minutes)).isoformat(timespec="seconds") + offset_text(minutes)


def generate(rng):
    big = rng.random() < 0.12
    activity = rng.sample(["open", "buy", "Open", "share"], rng.choice([1, 2, 2, 3]))
    closing = rng.sample(["delete", "leave", "close"], rng.choice([0, 1, 1, 2, 2]))
    neither = ["ping", "OPEN", "import"]
    days = sorted(rng.sample([0, 1, 2, 3, 6, 7, 8, 14], rng.choice([2, 3, 4, 5])))
    if rng.random() < 0.3:
        days = sorted({*days, rng.choice([28, 30, 60, 100])})

    # A Sunday, sometimes such that the weeks run over the end of a year or of a February
    sunday = datetime(2002, 1, 6) + timedelta(weeks=rng.randrange(52 * 96))
    if rng.random() < 0.3:
        year = rng.randrange(2002, 2097)
        near = datetime(year, *rng.choice([(1, 1), (3, 1), (12, 31)]))
        sunday = near - timedelta(days=near.isoweekday() % 7)
    weeks = sorted(rng.sample(range(5), rng.choice([1, 1, 2, 3])))
    until = sunday + timedelta(days=rng.choice([9, 16, 30, 45, 120]), seconds=rng.choice([0, 0, 1, 43200, 86399]))

    users, events = [], []

    def add(user, kind, moment):
        events.append({"user": user, "type": kind, "at": written(moment, rng.choice(OFFSETS))})

    for n in range(rng.randrange(60, 130) if big else rng.randrange(8, 20)):
        name, own = f"u{n}", rng.choice(OFFSETS)
        users.append({"id": name, "utc_offset": offset_text(own)})
        if rng.random() < 0.06:
            if rng.random() < 0.5:
                add(name, rng.choice(neither + closing), sunday + timedelta(days=rng.randrange(20)))
            continue

        # The start: often the first or the last second of a week on the user's own calendar
        local = sunday + timedelta(weeks=rng.choice(weeks))
        local += rng.choice([timedelta(0), timedelta(seconds=-1), timedelta(days=1), timedelta(days=1, seconds=-1),
                             timedelta(seconds=rng.randrange(7 * DAY)), timedelta(seconds=rng.randrange(7 * DAY))])
        start = local - timedelta(minutes=own)
        last = rng.choice(days)
        if rng.random() < 0.15:  # a day that ends at the very end of the observation, or a second too late
            start = until - timedelta(days=last + 1) + timedelta(seconds=rng.choice([0, 0, 1, -1]))
        add(name, rng.choice(activity), start)
        if rng.random() < 0.15:
            add(name, rng.choice(activity), start)  # equally early, so one of the two is a return
        if rng.random() < 0.15:
            add(name, rng.choice(neither), start - timedelta(seconds=rng.choice([1, 3600, 4 * DAY])))

        end = until
        if closing and rng.random() < 0.45:
            end = start + timedelta(days=rng.choice([last, last + 1, last + 1]), seconds=rng.choice([0, 0, -1, -1, 1, 5000]))
            if rng.random() < 0.04:
                end = start  # everything is ignored
            add(name, rng.choice(closing), end)
            if rng.random() < 0.5:  # back on a day that is cut short, just before the end
                add(name, rng.choice(activity), end - timedelta(seconds=rng.choice([1, 1, 3600])))
            if rng.random() < 0.3:
                add(name, rng.choice(closing), end + timedelta(seconds=rng.choice([1, DAY, 9 * DAY])))
            if rng.random() < 0.4:
                add(name, rng.choice(activity), end + timedelta(seconds=rng.choice([0, 0, 1, DAY // 2])))
        if end == until and rng.random() < 0.15:  # the same for the end that all share
            add(name, rng.choice(activity), start + timedelta(days=(until - start).days))
        if rng.random() < 0.2:
            add(name, rng.choice(activity), min(end, until) + timedelta(seconds=rng.choice([0, 0, -1, 1])))
        for _ in range(rng.choice([0, 1]) if big else rng.choice([0, 1, 1, 2, 3])):
            day = rng.choice(days)
            second = rng.choice([0, 0, DAY - 1, DAY - 1, -1, DAY, rng.randrange(DAY)])
            add(name, rng.choice(activity if rng.random() < 0.88 else neither), start + timedelta(days=day, seconds=second))

    rng.shuffle(users)
    rng.shuffle(events)
    return {"observed_until": written(until, rng.choice(OFFSETS)), "activity_types": activity, "closing_types": closing,
            "days": days, "users": users, "events": events}
