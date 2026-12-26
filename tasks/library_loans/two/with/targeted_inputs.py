"""Inputs with many days on or next to a due date, a reservation, a closed day or the grace limit."""
from datetime import date, timedelta

MEMBERS = ("ann", "anna", "bo", "cy", "zed")
TWINS = ("abe", "kim", "moe", "yan")


def generate(rng):
    """One input. `rng` is a random.Random. Days are counted from the first one."""
    large = rng.random() < 0.08
    start = date(rng.randint(2001, 2097), rng.randint(1, 12), rng.randint(1, 28))
    today = rng.randint(200, 280) if large else rng.randint(35, 80)
    grace = rng.choice((0, 0, 1, 2, 2, 3, 4)) if not large else rng.randint(0, 10)
    weekdays = rng.sample(range(1, 8), rng.choice((0, 1, 1, 2, 2, 2, 3, 3, 5, 6)))

    def weekday(n):
        return (start + timedelta(n)).isoweekday()

    closed = set(rng.sample(range(today + 20), rng.randint(2, 6)))
    if rng.random() < 0.5:
        run = rng.randint(3, today)
        closed |= set(range(run, run + rng.randint(3, 10)))
    if rng.random() < 0.35:
        closed.add(today)
    shut = [n for n in range(today + 20) if weekday(n) in weekdays and n not in closed]
    opened = set(rng.sample(shut, min(len(shut), rng.randint(2, 7))))

    def is_open(n):
        return n in opened or (n not in closed and weekday(n) not in weekdays)

    def roll(n):
        while not is_open(n):
            n += 1
        return n

    kinds = {
        "book": {"days": rng.randint(8, 16), "renewal_days": rng.randint(2, 7), "max_renewals": rng.randint(2, 3)},
        "film": {"days": rng.randint(1, 7), "renewal_days": rng.randint(5, 12), "max_renewals": rng.randint(1, 3)},
        "game": {"days": rng.randint(4, 12), "renewal_days": rng.randint(1, 10), "max_renewals": rng.randint(0, 2)},
    }
    if large:
        kinds["map"] = {"days": rng.randint(30, 100), "renewal_days": rng.randint(20, 100), "max_renewals": rng.randint(0, 10)}

    def due_day(borrowed, kind, requests, reserved):
        due, left = roll(borrowed + kind["days"] - 1), kind["max_renewals"]
        for day in requests:
            if left and day <= due and (reserved is None or day <= reserved):
                left -= 1
                due = max(due, roll(day + kind["renewal_days"] - 1))
        return due

    def make_loan():
        name = rng.choice(list(kinds))
        kind = kinds[name]
        if rng.random() < 0.25:
            borrowed = today - kind["days"] + 1 - rng.randint(0, grace + 4)
        else:
            borrowed = rng.randint(0, today - 3)
        borrowed = max(0, borrowed)
        requests = []
        for _ in range(rng.choice((0, 0, 1, 1, 2, 2, 3, 4))):
            after = requests[-1] if requests else borrowed
            due = due_day(borrowed, kind, requests, None)
            day = rng.choice((due, due, due - 1, due + 1, due + 2, due - kind["renewal_days"] + 1,
                              rng.randint(after + 1, max(after + 1, due)), rng.randint(after + 1, max(after + 1, due))))
            if after < day <= today:
                requests.append(day)
        reserved = None
        if requests and rng.random() < 0.5:
            reserved = max(borrowed, rng.choice(requests) - rng.choice((0, 0, 0, 1)))
        elif rng.random() < 0.2:
            reserved = rng.randint(borrowed, today)

        returned = None
        if rng.random() < 0.8:
            due = due_day(borrowed, kind, requests, reserved)
            aim = rng.choice(("limit", "limit", "over", "over", "over", "closed", "closed", "due", "any"))
            if aim in ("limit", "over"):
                returned = due
                for _ in range(grace + (rng.randint(0, 1) if aim == "limit" else rng.randint(1, 6))):
                    returned = roll(returned + 1)
            elif aim == "closed":
                days = [n for n in range(due + 1, min(today, due + 20) + 1) if not is_open(n)]
                returned = rng.choice(days) if days else due + 1
            elif aim == "due":
                returned = due + rng.randint(-1, 1)
            else:
                returned = rng.randint(borrowed, today)
            if returned > today and rng.random() < 0.5:
                returned = today
            if returned > today or returned < borrowed or (requests and returned <= requests[-1]):
                returned = None
        rng.shuffle(requests)
        return {"member": rng.choice(MEMBERS), "kind": name, "borrowed": borrowed, "requests": requests,
                "reserved": reserved, "returned": returned}

    loans = [make_loan() for _ in range(rng.randint(30, 45) if large else rng.randint(9, 15))]
    late = [loan for loan in loans if loan["returned"] is not None
            and loan["returned"] > due_day(loan["borrowed"], kinds[loan["kind"]], sorted(loan["requests"]), loan["reserved"])]
    if late:
        twin = max(rng.sample(late, min(3, len(late))), key=lambda loan: loan["returned"] - loan["borrowed"])
        for member in rng.sample(TWINS, rng.randint(2, 3)):
            loans.append({**twin, "member": member, "requests": list(twin["requests"])})
    rng.shuffle(loans)

    def text(n):
        return None if n is None else (start + timedelta(n)).isoformat()

    for loan in loans:
        loan["requests"] = [text(n) for n in loan["requests"]]
        for key in ("borrowed", "reserved", "returned"):
            loan[key] = text(loan[key])
    return {"today": text(today), "grace": grace, "closed_weekdays": weekdays,
            "closed_dates": [text(n) for n in rng.sample(sorted(closed), len(closed))],
            "open_dates": [text(n) for n in rng.sample(sorted(opened), len(opened))],
            "kinds": kinds, "loans": loans}
