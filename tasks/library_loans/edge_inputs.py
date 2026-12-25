"""The edge grader's inputs: the edges spec.md names, written from the spec alone.

Edges:
- no loans; a loan period of 1 day
- a loan period that ends on a closed weekday, and on a closed date; several closed days in a row
- a period that ends on a date that is open although its weekday is closed; a closed date on a closed weekday
- a request on the due date, and one on the day after it
- a request that the due date allows only because an earlier one was granted
- a request after `max_renewals` renewals; `max_renewals` 0
- a request on the day of the reservation, one the day before and one the day after
- a renewal that ends before the due date the loan already had
- requests listed out of order
- returned on the due date, on the day of borrowing, and on a closed day after the due date
- a check-in later than `today`
- an item still out: due today, overdue, and with `today` a closed day
- exactly `grace` overdue days, and one more; `grace` 0
- a closed day among the days after the due date
- a check-in whose next day is the last day of the member's earlier suspension, the day after it, and one more
- a member with two late items checked in on the same day
- a member's late items listed in another order than they were checked in
- two members suspended until the same day
"""
from datetime import date, timedelta

MEMBERS = ["ana", "ben", "cleo", "dan"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    begin = date(2024, 1, 1) + timedelta(days=rng.choice([0, 30, 50, 180, 340, 365, rng.randint(0, 700)]))
    today = rng.randint(35, 75)  # days are counted from `begin`
    weekdays = rng.choice([[], [7], [7], [6, 7], [7, 6], [1], [3, 7], [2, 3, 4, 5, 6, 7]])
    shut = [day for day in range(today + 150) if (begin + timedelta(days=day)).isoweekday() in weekdays]
    usual = [day for day in shut if day < today + 15]
    closed, opened = set(), set()
    for _ in range(rng.choice([0, 1, 2, 3])):
        day = rng.choice([*usual, rng.randint(0, today)]) + rng.choice([0, 1, 1, 2])
        closed |= set(range(day, day + rng.choice([1, 1, 2, 4])))
    if rng.random() < 0.3:
        closed.add(today)
    if usual:
        opened = set(rng.sample(usual, rng.choice([0, 1, 2, 3]))) - closed
    kinds = {
        kind: {"days": rng.choice([1, 2, 7, 7, 10, 14]), "renewal_days": rng.choice([1, 3, 7, 7, 14]),
               "max_renewals": rng.choice([0, 1, 1, 2, 3])}
        for kind in rng.sample(["book", "film", "game"], rng.randint(1, 3))
    }
    plan = _Plan(rng, begin, today, set(shut) - opened | closed, kinds, rng.choice([0, 0, 1, 2, 5]))
    many = 0 if rng.random() < 0.04 else rng.randint(20, 30) if rng.random() < 0.06 else rng.randint(2, 8)
    members = rng.sample(MEMBERS, rng.randint(1, 3))
    loans = []
    while len(loans) < many:
        loans.append(plan.loan(rng.choice(members)))
        if rng.random() < 0.2:  # the same loan once more, for the same member or another one
            loans.append(loans[-1] | {"member": rng.choice(MEMBERS), "requests": list(loans[-1]["requests"])})
    rng.shuffle(loans)
    return {
        "today": plan.text(today), "grace": plan.grace, "closed_weekdays": list(weekdays),
        "closed_dates": [plan.text(day) for day in rng.sample(sorted(closed), len(closed))],
        "open_dates": [plan.text(day) for day in rng.sample(sorted(opened), len(opened))],
        "kinds": kinds, "loans": loans,
    }


class _Plan:
    """The calendar and what is needed to aim a loan at an edge of it."""

    def __init__(self, rng, begin, today, closed, kinds, grace):
        self.rng, self.begin, self.today, self.closed, self.kinds, self.grace = rng, begin, today, closed, kinds, grace
        self.until = {}  # member: last day of the latest suspension so far

    def text(self, day):
        return (self.begin + timedelta(days=day)).isoformat()

    def next_open(self, day):
        while day in self.closed:
            day += 1
        return day

    def loan(self, member):
        rng = self.rng
        name = rng.choice(list(self.kinds))
        kind = self.kinds[name]
        borrowed = rng.randint(0, self.today - 5)
        aim = None
        if member in self.until and rng.random() < 0.6:  # back around the end of the member's suspension
            aim = self.until[member] + rng.choice([-2, -1, 0, 0])
            borrowed = min(self.today, max(0, aim - kind["days"] - self.grace - rng.randint(1, 5)))
        elif rng.random() < 0.25:  # due around today
            borrowed = max(0, min(self.today, self.today - kind["days"] + rng.choice([-3, 0, 1, 1])))
        due = self.next_open(borrowed + kind["days"] - 1)

        requests, granted, reserved = [], 0, None
        for _ in range(0 if aim else rng.choice([0, 0, 1, 2, 3, 4])):
            before = max([borrowed, *requests])
            day = rng.choice([due, due, due, due + 1, due - 1, before + 1, (before + due) // 2])
            if not before < day <= self.today:
                continue
            requests.append(day)
            if reserved is None and rng.random() < 0.3:
                reserved = max(borrowed, day + rng.choice([-1, 0, 0, 1]))
            if day <= due and granted < kind["max_renewals"] and not (reserved is not None and reserved < day):
                granted += 1
                due = max(due, self.next_open(day + kind["renewal_days"] - 1))
        if reserved is None and rng.random() < 0.15:
            reserved = rng.randint(borrowed, self.today)

        returned = aim
        if aim is None and rng.random() < 0.85:
            late = [day for day in range(due + 1, due + 80) if day not in self.closed]
            shut = [day for day in range(due + 1, due + 15) if day in self.closed]
            on_grace = late[self.grace - 1] if self.grace else due
            returned = rng.choice([
                due, on_grace, late[self.grace], late[self.grace], late[self.grace + 2], rng.choice(shut or late[:9]),
                rng.choice(shut or late[:9]), borrowed if not requests else due,
            ])
        if returned is not None and not max([borrowed, *(day + 1 for day in requests)]) <= returned <= self.today:
            returned = self.today if self.today in self.closed and self.today not in requests else None
        if returned is not None:
            check_in = self.next_open(returned)
            overdue = sum(day not in self.closed for day in range(due + 1, check_in + 1))
            if overdue > self.grace:
                self.until[member] = max(self.until.get(member, 0), check_in) + overdue
        if reserved is not None:
            reserved = min(reserved, self.today)
        rng.shuffle(requests)
        return {
            "member": member, "kind": name, "borrowed": self.text(borrowed),
            "requests": [self.text(day) for day in requests],
            "reserved": None if reserved is None else self.text(reserved),
            "returned": None if returned is None else self.text(returned),
        }
