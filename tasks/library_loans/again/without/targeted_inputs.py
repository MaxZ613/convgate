"""Small, dense inputs for library_loans: requests, reservations, returns and suspensions on and next to their limits."""
from datetime import date

KINDS = ("book", "film", "game", "map", "disc")
MEMBERS = ("ana", "ben", "cleo", "dan", "eva", "al", "bea", "zoe")


def _text(day):
    return date.fromordinal(day).isoformat()


class _Calendar:
    def __init__(self, weekdays, closed, opened):
        self.weekdays, self.closed, self.opened = weekdays, closed, opened

    def is_open(self, day):
        return day in self.opened or not (day in self.closed or (day - 1) % 7 + 1 in self.weekdays)

    def roll(self, day):
        while not self.is_open(day):
            day += 1
        return day


def _calendar(rng, start, today):
    weekdays = rng.sample(range(1, 8), rng.choice((0, 1, 1, 1, 2, 2, 2, 3, 3, 6)))
    if weekdays and rng.random() < 0.4 and 7 not in weekdays:
        weekdays[0] = 7
    size = today - start
    closed, opened = set(), set()
    for _ in range(rng.randint(1, 3)):
        day = start + rng.randint(0, size + 8)
        closed.update(range(day, day + rng.choice((1, 1, 2, 3))))
    if rng.random() < 0.35:
        closed.add(today)
    shut = [day for day in range(start, today + 8) if (day - 1) % 7 + 1 in weekdays and day not in closed]
    opened.update(rng.sample(shut, min(len(shut), rng.randint(1, 4))))
    if rng.random() < 0.3:
        opened.add(start + rng.randint(0, size))
    return _Calendar(weekdays, closed - opened, opened)


def _loan(rng, calendar, kinds, start, today, grace, ends, member):
    name = rng.choice(list(kinds))
    kind = kinds[name]
    days, target = kind["days"], None
    borrowed = rng.randint(start, max(start, today - days - rng.randint(0, 8)))
    still_out = rng.random() < 0.22
    if still_out and rng.random() < 0.7:
        borrowed = today - days + 1 - rng.randint(0, 2 * grace + 5)
    elif member in ends and rng.random() < 0.6:
        target = ends[member] + rng.choice((-2, -1, 0, 0, 1, 1, 2))
        borrowed = target - days + 1 - rng.randint(grace + 1, grace + 5)
    borrowed = min(today, max(start, borrowed))

    due, granted, requests, last = calendar.roll(borrowed + days - 1), 0, [], borrowed
    if target is None:
        for _ in range(rng.choice((0, 1, 1, 2, 2, 3))):
            day = rng.choice((due, due, due - 1, due + 1, last + 1, rng.randint(last + 1, max(last + 1, due))))
            if not last < day <= today:
                continue
            requests.append(day)
            last = day
            if day <= due and granted < kind["max_renewals"]:
                granted += 1
                due = max(due, calendar.roll(day + kind["renewal_days"] - 1))
    reserved = None
    if rng.random() < 0.35:
        near = [day - before for day in requests for before in (0, 0, 1)] or [borrowed]
        reserved = min(today, max(borrowed, rng.choice(near)))
        due, granted = calendar.roll(borrowed + days - 1), 0
        for day in requests:
            if day <= due and day <= reserved and granted < kind["max_renewals"]:
                granted += 1
                due = max(due, calendar.roll(day + kind["renewal_days"] - 1))

    returned = None
    if not still_out:
        returned = target
        if target is None:
            wanted = rng.choice((0, 1, grace, grace, grace + 1, grace + 1, grace + 2, grace + 3, grace + 5))
            returned = due - (rng.random() < 0.1)
            for _ in range(wanted):
                returned = calendar.roll(returned + 1)
            shut = [day for day in range(returned - 3, returned) if day > due and not calendar.is_open(day)]
            if shut and rng.random() < 0.6:
                returned = rng.choice(shut)
        returned = min(today, max(returned, borrowed, last + 1 if requests else borrowed))
        if requests and returned <= last:
            returned = None
    if returned is not None:
        checked_in = calendar.roll(returned)
        overdue = sum(calendar.is_open(day) for day in range(due + 1, checked_in + 1))
        if overdue > grace:
            ends[member] = max(checked_in, ends.get(member, 0)) + overdue
    rng.shuffle(requests)
    return {
        "member": member,
        "kind": name,
        "borrowed": _text(borrowed),
        "requests": [_text(day) for day in requests],
        "reserved": None if reserved is None else _text(reserved),
        "returned": None if returned is None else _text(returned),
    }


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    long = rng.random() < 0.1
    size = rng.randint(120, 250) if long else rng.randint(28, 50)
    start = rng.randint(date(2000, 1, 1).toordinal(), date(2098, 12, 1).toordinal())
    if rng.random() < 0.3:
        start = date(rng.randint(2001, 2097), rng.choice((2, 12)), rng.randint(1, 25)).toordinal()
    today = start + size
    grace = rng.choice((0, 0, 1, 1, 2, 3, 4)) if rng.random() < 0.95 else rng.randint(5, 10)
    calendar = _calendar(rng, start, today)
    kinds = {}
    for name in rng.sample(KINDS, rng.choice((1, 2, 2, 2, 3))):
        most = 100 if long else 12
        kinds[name] = {
            "days": rng.randint(1, most),
            "renewal_days": rng.randint(1, most),
            "max_renewals": rng.choice((0, 1, 1, 2, 2, 3)),
        }
    count = 0 if rng.random() < 0.02 else rng.randint(5, 8) if rng.random() < 0.93 else rng.randint(15, 30)
    members = rng.sample(MEMBERS, rng.randint(2, 4))
    loans, ends = [], {}
    for _ in range(count):
        loans.append(_loan(rng, calendar, kinds, start, today, grace, ends, rng.choice(members)))
    if loans and rng.random() < 0.3:
        loans.append({**rng.choice(loans), "member": rng.choice(MEMBERS)})
    rng.shuffle(loans)
    closed, opened = sorted(calendar.closed), sorted(calendar.opened)
    rng.shuffle(closed)
    rng.shuffle(opened)
    return {
        "today": _text(today),
        "grace": grace,
        "closed_weekdays": calendar.weekdays,
        "closed_dates": [_text(day) for day in closed],
        "open_dates": [_text(day) for day in opened],
        "kinds": kinds,
        "loans": loans,
    }
