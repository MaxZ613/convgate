"""Inputs aimed at the edges in spec.md: closed days, due dates, renewal limits, the grace limit, chained suspensions."""
from datetime import date

NAMES = ("ana", "an", "bo", "zed", "mia", "anab", "kim", "b", "yan", "abcdefghijkl")
KINDS = ("film", "book", "game", "map", "a", "disc")
STARTS = ("2000-01-01", "2023-12-01", "2024-01-20", "2024-06-10", "2025-02-01", "2026-10-15", "2027-12-20", "2099-08-20")


def _number(text):
    return date.fromisoformat(text).toordinal()


def _text(day):
    return date.fromordinal(day).isoformat()


def generate(rng):
    """One input. `rng` is a random.Random."""
    first = _number(rng.choice(STARTS)) + rng.randint(0, 20)
    today = first + rng.randint(30, 70)
    weekdays, closed, opened = _closing(rng, first, today)

    def is_open(day):
        return day in opened or (day not in closed and (day - 1) % 7 + 1 not in weekdays)

    if rng.random() < 0.35:
        for day in range(today, today - 7, -1):
            if not is_open(day):
                today = day
                break
    grace = rng.choice((0, 0, 1, 1, 2, 2, 3, 4, 10))
    kinds = {}
    for name in rng.sample(KINDS, rng.randint(2, 4)):
        days = rng.choice((1, 2, 3, 5, 7, 7, 10, 14, 21))
        kinds[name] = {"days": days, "renewal_days": rng.choice((1, 2, 3, 5, 7, 10, days, 14)),
                       "max_renewals": rng.choice((0, 1, 1, 2, 2, 3, 4))}
    if rng.random() < 0.1:
        kinds[rng.choice(list(kinds))]["renewal_days"] = 100
    if rng.random() < 0.1:
        kinds[rng.choice(list(kinds))]["days"] = 100
    members = rng.sample(NAMES, rng.randint(3, 5))
    count = rng.randint(30, 50) if rng.random() < 0.05 else rng.randint(7, 13)
    loans = [_loan(rng, first, today, grace, kinds, rng.choice(members), is_open) for _ in range(count)]
    for _ in range(rng.randint(1, 2)):
        late = [loan for loan in loans if loan["returned"]] or loans
        twin = dict(rng.choice(late), member=rng.choice(NAMES))
        loans.insert(rng.randint(0, len(loans)), dict(twin, requests=list(twin["requests"])))
    for values in (weekdays, closed, opened):
        rng.shuffle(values)
    return {"today": _text(today), "grace": grace, "closed_weekdays": weekdays,
            "closed_dates": [_text(day) for day in closed], "open_dates": [_text(day) for day in opened],
            "kinds": kinds, "loans": loans}


def _closing(rng, first, today):
    """Closed weekdays, closed dates (some in runs, some next to closed weekdays) and open dates."""
    style = rng.random()
    if style < 0.1:
        weekdays = []
    elif style < 0.2:
        weekdays = rng.sample(range(1, 8), rng.choice((4, 5, 6)))
    elif style < 0.6:
        weekdays = rng.choice(([7], [1], [6, 7], [7, 1], [5, 6]))[:]
    else:
        weekdays = rng.sample(range(1, 8), rng.randint(1, 3))
    span = range(first, today + 20)
    closed = set()
    for _ in range(rng.randint(0, 3)):
        start = rng.choice(span)
        if weekdays and rng.random() < 0.5:
            while (start - 1) % 7 + 1 not in weekdays:
                start += 1
            start += 1
        closed.update(range(start, start + rng.choice((1, 1, 2, 3))))
    if rng.random() < 0.04:
        start = rng.choice(span)
        closed.update(day for day in range(start, min(start + 150, _number("2099-12-31"))) if (day - 1) % 7 + 1 not in weekdays)
        closed = set(sorted(closed)[:40])
    normally_closed = [day for day in span if (day - 1) % 7 + 1 in weekdays and day not in closed]
    opened = set(rng.sample(normally_closed, min(len(normally_closed), rng.randint(0, 5))))
    if rng.random() < 0.3:
        opened.update({rng.choice(span)} - closed)
    return weekdays, sorted(closed), sorted(opened)


def _next_open(day, is_open):
    while not is_open(day):
        day += 1
    return day


def _loan(rng, first, today, grace, kinds, member, is_open):
    kind = rng.choice(list(kinds))
    days, renewal, most = (kinds[kind][key] for key in ("days", "renewal_days", "max_renewals"))
    out = rng.random() < 0.2
    if out:
        borrowed = today - days + 1 - rng.randint(-2, grace + 5)
    else:
        borrowed = rng.randint(first, max(first, today - min(days, 20) - 3))
    borrowed = min(today, max(first, borrowed))

    due = _next_open(borrowed + days - 1, is_open)
    requests, granted = [], 0
    for _ in range(rng.choice((0, 0, 1, 1, 2, 3, most + 1))):
        last = requests[-1] if requests else borrowed
        day = rng.choice((due, due, due + 1, due - 1, last + 1, rng.randint(last + 1, max(last + 1, due))))
        if not last < day <= today:
            continue
        requests.append(day)
        if day <= due and granted < most:
            granted += 1
            due = max(due, _next_open(day + renewal - 1, is_open))

    reserved = None
    if requests and rng.random() < 0.4:
        reserved = rng.choice(requests) - rng.choice((0, 0, 1))
    elif rng.random() < 0.15:
        reserved = rng.randint(borrowed, today)

    due, granted = _next_open(borrowed + days - 1, is_open), 0
    for day in requests:
        if day <= due and granted < most and (reserved is None or day <= reserved):
            granted += 1
            due = max(due, _next_open(day + renewal - 1, is_open))

    returned = None
    if not out:
        returned = due
        for _ in range(rng.choice((0, 1, grace, grace + 1, grace + 1, grace + 2, grace + 4, grace + 8))):
            returned = _next_open(returned + 1, is_open)
        if rng.random() < 0.4:
            while returned > due + 1 and is_open(returned - 1):
                returned -= 1
            if returned > due + 1:
                returned -= 1
        if rng.random() < 0.08:
            returned = rng.randint(borrowed, max(borrowed, due))
        returned = min(today, max(borrowed, returned))
        requests = [day for day in requests if day < returned]
    rng.shuffle(requests)
    return {"member": member, "kind": kind, "borrowed": _text(borrowed), "requests": [_text(day) for day in requests],
            "reserved": None if reserved is None else _text(reserved),
            "returned": None if returned is None else _text(returned)}
