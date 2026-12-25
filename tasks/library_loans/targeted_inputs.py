"""Inputs for library_loans, made to sit on the edges of the rules of spec.md."""
from datetime import date, timedelta

NAMES = ["b", "ab", "aa", "z", "bo", "a"]


def generate(rng):
    if rng.random() < 0.15:
        today = date(rng.randint(2001, 2097), *rng.choice([(1, 9), (3, 4), (12, 30)]))
    else:
        today = date(2001, 1, 1) + timedelta(rng.randrange(35000))

    def day(n):  # days are counted from today
        return str(today + timedelta(n))

    weekdays = rng.sample(range(1, 8), rng.choice([0, 1, 1, 2, 2, 2, 3, 5]))
    near = list(range(-60, 25))
    normal = {n for n in near if (today + timedelta(n)).isoweekday() not in weekdays}
    opened = {n for n in near if n not in normal and rng.random() < 0.35}
    opened |= set(rng.sample(sorted(normal), rng.randint(0, 2)))
    closed = {n for n in near if n in normal - opened and rng.random() < 0.1}
    closed |= set(rng.sample(sorted(set(near) - normal - opened), min(1, len(set(near) - normal - opened))))
    if rng.random() < 0.3:  # a closed week
        start = rng.randint(-40, 5)
        closed |= {n for n in range(start, start + rng.randint(3, 9))} - opened
    closed, opened = sorted(closed)[:16], sorted(opened)[:35]

    def is_open(n):
        return n in opened or (n not in closed and (today + timedelta(n)).isoweekday() not in weekdays)

    def on_open(n):
        while not is_open(n):
            n += 1
        return n

    kinds = {name: {"days": rng.choice([1, 2, 5, 7, 10, 14, 14, 21, 28]), "renewal_days": rng.choice([1, 2, 3, 7, 7, 10, 14, 21]),
                    "max_renewals": rng.choice([0, 1, 2, 2, 3, 10])} for name in rng.sample(["book", "film", "map", "game"], 3)}
    members, loans = rng.sample(NAMES, rng.randint(2, 4)), []
    for _ in range(rng.randint(12, 18)):
        kind = rng.choice(list(kinds))
        rule = kinds[kind]
        borrowed = -rng.choice([rng.randint(0, 50), rng.randint(5, 40), rng.randint(5, 40)])
        due, requests = on_open(borrowed + rule["days"] - 1), set()
        for _ in range(rng.choice([0, 0, 1, 2, 3, 4])):
            request = rng.choice([due, due, due + 1, due - 1, borrowed + 1, rng.randint(borrowed, due), due - rng.randint(0, 6)])
            if borrowed < request <= 0:
                requests.add(request)
                if request <= due:
                    due = max(due, on_open(request + rule["renewal_days"] - 1))
        latest = max(requests, default=borrowed)
        returned = None
        if latest < 0 and rng.random() < 0.75:
            returned = rng.choice([due, due + 1, due + rng.randint(1, 6), due + rng.randint(1, 15), due + rng.randint(1, 15),
                                   rng.randint(latest + 1, 0)])
            returned = min(0, max(latest + 1, returned))
        reserved = None
        if rng.random() < 0.4:
            reserved = rng.choice([*requests, *requests, latest, latest - 1, latest + 1, rng.randint(borrowed, 0)])
            reserved = min(0, max(borrowed, reserved))
        requests = list(requests)
        rng.shuffle(requests)
        loans.append({"member": rng.choice(members), "kind": kind, "borrowed": day(borrowed), "requests": [day(n) for n in requests],
                      "reserved": None if reserved is None else day(reserved), "returned": None if returned is None else day(returned)})
    rng.shuffle(closed)
    rng.shuffle(opened)
    return {"today": str(today), "grace": rng.choice([0, 0, 1, 2, 3, 5]), "closed_weekdays": weekdays,
            "closed_dates": [day(n) for n in closed], "open_dates": [day(n) for n in opened], "kinds": kinds, "loans": loans}
