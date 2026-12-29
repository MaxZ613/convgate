"""Truth inputs: short periods, many closed days, and dates close to the limits. No grader sees them."""
from datetime import date, timedelta

FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _mixed, _renewals, _renewals, _members, _members, _extreme])(rng)


def _input(rng, first, span, loans, kinds, **fields):
    """`first` is the earliest day; every other day is a number of days after it."""
    today = first + timedelta(days=span)
    some = rng.sample(range(span + 1), min(span + 1, rng.randint(0, 8)))
    cut = rng.randint(0, len(some))
    data = {
        "today": today.isoformat(),
        "grace": rng.choice([0, 0, 1, 2, 3]),
        "closed_weekdays": rng.sample(range(1, 8), rng.choice([0, 1, 2, 2, 3, 6])),
        "closed_dates": _texts(first, some[:cut]),
        "open_dates": _texts(first, some[cut:]),
        "kinds": kinds,
        "loans": loans,
    }
    return data | fields


def _texts(first, numbers):
    return [(first + timedelta(days=n)).isoformat() for n in numbers]


def _first(rng, span):
    """Any year, often with a year's end or a leap day inside."""
    day = date(rng.randint(2000, 2099), *rng.choice([(1, 1), (2, 10), (6, 3), (12, 15)])) + timedelta(days=rng.randint(0, 9))
    return min(day, LAST - timedelta(days=span))


def _kinds(rng, longest=8):
    return {
        name: {"days": rng.randint(1, longest), "renewal_days": rng.randint(1, longest), "max_renewals": rng.randint(0, 3)}
        for name in rng.sample(["book", "film", "game"], rng.randint(1, 3))
    }


def _loan(rng, first, span, kinds, members, out=0.25, most_requests=4, reserve=0.4):
    borrowed = rng.randint(0, span)
    kind = rng.choice(sorted(kinds))
    returned = None if rng.random() < out else min(span, borrowed + rng.randint(0, 3 * kinds[kind]["days"] + 6))
    possible = range(borrowed + 1, (span + 1) if returned is None else returned)[: 5 * kinds[kind]["days"]]
    requests = rng.sample(possible, min(len(possible), rng.randint(0, most_requests)))
    reserved = None
    if rng.random() < reserve:
        reserved = rng.choice(requests) + rng.choice([-1, 0, 0]) if requests else rng.randint(borrowed, span)
        reserved = max(borrowed, reserved)
    texts = _texts(first, requests)
    return {
        "member": rng.choice(members), "kind": kind, "borrowed": _texts(first, [borrowed])[0], "requests": texts,
        "reserved": None if reserved is None else _texts(first, [reserved])[0],
        "returned": None if returned is None else _texts(first, [returned])[0],
    }


def _mixed(rng):
    """A bit of everything."""
    span = rng.randint(0, 40)
    first, kinds = _first(rng, span), _kinds(rng)
    loans = [_loan(rng, first, span, kinds, ["a", "ab", "b"]) for _ in range(rng.randint(0, 6))]
    return _input(rng, first, span, loans, kinds)


def _renewals(rng):
    """Many requests, some of them early enough that the renewal period ends before the due date."""
    span = rng.randint(15, 60)
    first, kinds = _first(rng, span), _kinds(rng, longest=12)
    loans = [_loan(rng, first, span, kinds, ["a", "b"], most_requests=9, reserve=0.3) for _ in range(rng.randint(1, 5))]
    return _input(rng, first, span, loans, kinds)


def _members(rng):
    """One to three members with many late returns close together, so that suspensions meet."""
    span = rng.randint(15, 40)
    first, kinds = _first(rng, span), _kinds(rng, longest=4)
    members = rng.sample(["zoe", "al", "alf", "kim"], rng.randint(1, 3))
    loans = [_loan(rng, first, span, kinds, members, out=0.1, most_requests=1) for _ in range(rng.randint(2, 8))]
    if rng.random() < 0.4:  # everybody returns the same, so that suspensions end on the same day
        loans = [loan | {"member": member} for loan in loans[:4] for member in members]
    return _input(rng, first, span, loans, kinds)


def _extreme(rng):
    """The biggest sizes the spec allows, the first and last years, and long closures."""
    span = 400
    first = rng.choice([FIRST, LAST - timedelta(days=span), date(2023, 12, 1)])
    kinds = {
        name: {"days": rng.choice([1, 30, 100]), "renewal_days": rng.choice([1, 30, 100]), "max_renewals": rng.choice([0, 1, 10])}
        for name in ("a", "b", "c", "d", "e", "f")
    }
    members = rng.choice([["x"], ["x", "y", "zzzzzzzzzzzz"]])
    loans = [_loan(rng, first, span, kinds, members, most_requests=10) for _ in range(rng.choice([0, 1, 20, 60]))]
    begin = rng.randint(0, span - 40)
    return _input(rng, first, span, loans, kinds, grace=rng.choice([0, 10]),
                  closed_dates=_texts(first, range(begin, begin + 40)), open_dates=[])


# For the gap of docs/truth-gaps.md. Nothing above uses what follows.

def _after_today(rng):
    """Closed and open dates after `today`, where a due date or a check-in falls on them."""
    span, ahead = rng.choice([5, 12, 30, 90]), rng.choice([10, 25, 60, 120])
    first = min(_first(rng, span), LAST - timedelta(days=span + 250))
    today = first + timedelta(days=span)
    kinds = _kinds(rng, longest=rng.choice([8, 20, 100]))
    weekdays = rng.sample(range(1, 8), rng.choice([0, 1, 2, 2, 2, 3, 6]))
    closed, opened = set(), set()

    def close(day, days):
        """No open day from `day` on, for `days` days."""
        for n in range(days):
            if (day + timedelta(days=n)).isoweekday() not in weekdays:
                closed.add(day + timedelta(days=n))

    loans = [_loan(rng, first, span, kinds, ["a", "ab", "b"], out=0.4) for _ in range(rng.choice([1, 1, 2, 4, 15]))]
    if rng.random() < 0.5:  # a late return on one of the last days, with the library closed from then until after `today`
        back = rng.choice([0, 0, 1, 2])
        for loan in rng.sample(loans, rng.randint(1, len(loans))):
            borrowed = first + timedelta(days=rng.randint(0, span // 4))
            loan |= {"borrowed": borrowed.isoformat(), "requests": [], "reserved": None, "returned": (today - timedelta(days=back)).isoformat()}
            kinds[loan["kind"]]["days"] = rng.randint(1, 1 + span // 4)
        close(today - timedelta(days=back), back + 1 + rng.randint(1, 5))
    ends = []  # last days of loan periods and renewal periods after `today`
    for loan in loans:
        kind = kinds[loan["kind"]]
        ends.append(date.fromisoformat(loan["borrowed"]) + timedelta(days=kind["days"] - 1))
        ends += [date.fromisoformat(request) + timedelta(days=kind["renewal_days"] - 1) for request in loan["requests"]]
    ends = sorted({day for day in ends if day > today})
    if not ends and not any(day > today for day in closed):
        return _after_today(rng)
    for day in rng.sample(ends, min(len(ends), 4)):
        if day.isoweekday() in weekdays and rng.random() < 0.75:
            opened.add(day + timedelta(days=rng.choice([0, 0, 0, 1])))
        else:
            close(day, rng.choice([1, 1, 2, 3, 6]))
    for n in rng.sample(range(-span, ahead), rng.choice([0, 2, 5])):
        rng.choice([closed, opened]).add(today + timedelta(days=n))
    closed = rng.sample(sorted(closed), min(len(closed), 40))
    opened = rng.sample(sorted(opened - set(closed)), min(len(opened - set(closed)), 40))
    return {"today": today.isoformat(), "grace": rng.choice([0, 0, 0, 1, 3]), "closed_weekdays": weekdays,
            "closed_dates": [day.isoformat() for day in closed], "open_dates": [day.isoformat() for day in opened],
            "kinds": kinds, "loans": loans}


GAPS = [("after_today", 150, _after_today)]
