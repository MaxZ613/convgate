"""Fill two tables keyed by date text, next open day and open days so far, and look everything up in them."""

from datetime import date, timedelta


def build_tables(data):
    begin = min([data["today"]] + [loan["borrowed"] for loan in data["loans"]])
    start = date.fromisoformat(begin)
    length = (date.fromisoformat(data["today"]) - start).days + 500
    days = [start + timedelta(days=n) for n in range(length)]
    names = [d.isoformat() for d in days]

    is_open = {name: d.isoweekday() not in data["closed_weekdays"] for name, d in zip(names, days)}
    for name in data["closed_dates"]:
        is_open[name] = False
    for name in data["open_dates"]:
        is_open[name] = True

    so_far, count = {}, 0
    for name in names:
        count += is_open[name]
        so_far[name] = count
    next_open, upcoming = {}, None
    for name in reversed(names):
        if is_open[name]:
            upcoming = name
        next_open[name] = upcoming
    return so_far, next_open


def plus(name, days):
    return (date.fromisoformat(name) + timedelta(days=days)).isoformat()


def solve(data):
    so_far, next_open = build_tables(data)
    entries = []
    fines = {}  # member -> {check-in day: suspended days}
    for loan in data["loans"]:
        kind = data["kinds"][loan["kind"]]
        due = next_open[plus(loan["borrowed"], kind["days"] - 1)]
        allowed = kind["max_renewals"]
        left = allowed
        pending = sorted(loan["requests"], reverse=True)
        if loan["reserved"]:
            pending = [r for r in pending if r <= loan["reserved"]]
        while pending and left:
            request = pending.pop()
            if request <= due:
                left -= 1
                due = max(due, next_open[plus(request, kind["renewal_days"] - 1)])

        back = loan["returned"]
        final = next_open[back] if back else data["today"]
        late = so_far[final] - so_far[due] if final > due else 0
        late = late if late > data["grace"] else 0
        entries.append({"due": due, "renewals": allowed - left, "overdue": late})
        if back and late:
            days = fines.setdefault(loan["member"], {})
            days[final] = days.get(final, 0) + late  # same check-in day: one directly follows the other

    suspended = []
    for member in sorted(fines):
        until = ""
        for check_in in sorted(fines[member]):
            until = plus(max(until, check_in), fines[member][check_in])
        suspended.append({"member": member, "until": until})
    suspended.sort(key=lambda s: s["until"], reverse=True)
    return {"loans": entries, "suspended": suspended}
