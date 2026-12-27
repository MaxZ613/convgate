"""Inputs aimed at the limits in spec.md: closed days, last days of periods, the grace limit, suspensions that meet."""
from datetime import date, timedelta

DAY = timedelta(days=1)
MEMBERS = ("ana", "ben", "cleo", "dan", "eva", "finn")
KINDS = ("book", "film", "game")


def generate(rng):
    """One input. `rng` is a random.Random."""
    first = date(2001, 1, 1) + rng.randint(0, 35500) * DAY
    large = rng.random() < 0.08
    length = rng.randint(120, 300) if large else rng.randint(35, 80)
    today = first + length * DAY
    weekdays = rng.sample(range(1, 8), rng.choice((0, 1, 1, 2, 2, 2, 3, 3, 5)))
    days = [first + n * DAY for n in range(length + 1)]
    normal = [d for d in days if d.isoweekday() not in weekdays]
    shut = [d for d in days if d.isoweekday() in weekdays]
    start = rng.randrange(len(normal))
    closed = set(rng.sample(normal, min(len(normal), rng.randint(1, 5)))) | set(normal[start:start + rng.randint(0, 3)])
    opened = set(rng.sample(shut, min(len(shut), rng.randint(1, 6))))
    if rng.random() < 0.2:
        opened |= set(rng.sample(normal, 2)) - closed
    if rng.random() < 0.4 and today not in opened:
        closed.add(today)

    def is_open(day):
        return day in opened or (day not in closed and day.isoweekday() not in weekdays)

    def ahead(day, count):
        """The open day `count` open days after `day`; with 0 `day` itself if open, else the next one."""
        while not is_open(day):
            day += DAY
        for _ in range(count):
            day += DAY
            while not is_open(day):
                day += DAY
        return day

    grace = rng.choice((0, 0, 1, 1, 2, 3, 4))
    longest = 100 if large else 16
    kinds = {
        name: {"days": rng.randint(1, longest), "renewal_days": rng.randint(1, longest),
               "max_renewals": rng.choice((0, 1, 1, 2, 2, 3))}
        for name in rng.sample(KINDS, rng.randint(1, 3))
    }
    members = rng.sample(MEMBERS, rng.randint(2, 4))
    loans = []
    for _ in range(rng.randint(12, 25) if large else rng.randint(4, 9)):
        loans.append(_loan(rng, first, today, kinds, grace, ahead, members))
    if rng.random() < 0.4:
        twin = dict(rng.choice(loans), member=rng.choice(MEMBERS))
        loans.insert(rng.randint(0, len(loans)), dict(twin, requests=list(twin["requests"])))
    if rng.random() < 0.03:
        loans = []
    rng.shuffle(loans)

    def texts(some):
        some = sorted(some)
        rng.shuffle(some)
        return [d.isoformat() for d in some]

    return {"today": today.isoformat(), "grace": grace, "closed_weekdays": weekdays,
            "closed_dates": texts(closed), "open_dates": texts(opened), "kinds": kinds, "loans": loans}


def _loan(rng, first, today, kinds, grace, ahead, members):
    name = rng.choice(sorted(kinds))
    kind = kinds[name]
    span = (today - first).days
    borrowed = first + rng.randint(0, max(1, span * 2 // 3)) * DAY
    due = ahead(borrowed + (kind["days"] - 1) * DAY, 0)
    last, requests = borrowed, []
    for _ in range(rng.choice((0, 0, 1, 1, 2, 3, 4))):
        asked = rng.choice((due, due, due + DAY, last + DAY, due - DAY, last + rng.randint(1, 8) * DAY,
                            borrowed + (kind["days"] - 1) * DAY))
        if not last < asked <= today:
            continue
        requests.append(asked)
        last = asked
        if asked <= due and len(requests) <= kind["max_renewals"]:
            due = max(due, ahead(asked + (kind["renewal_days"] - 1) * DAY, 0))
    reserved = None
    if rng.random() < 0.35:
        reserved = rng.choice((*requests, *(d - DAY for d in requests), borrowed + rng.randint(0, 20) * DAY))
        reserved = min(max(reserved, borrowed), today)
    returned = None
    if rng.random() < 0.8:
        late = ahead(due, max(0, grace + rng.choice((-1, 0, 0, 1, 1, 1, 2, 3, 4, 6))))
        returned = late + rng.choice((0, 0, 0, 1, 1, -1)) * DAY
        returned = min(max(returned, last + DAY), today)
        if returned <= last and requests:
            returned = None
    requests = [d.isoformat() for d in requests]
    rng.shuffle(requests)
    return {"member": rng.choice(members), "kind": name, "borrowed": borrowed.isoformat(), "requests": requests,
            "reserved": reserved and reserved.isoformat(), "returned": returned and returned.isoformat()}
