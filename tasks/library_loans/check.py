"""The reference answer, and the check the graders use. Every input has exactly one answer."""
from datetime import date, timedelta

DAY = timedelta(days=1)


def reference(data):
    closed, opened = set(data["closed_dates"]), set(data["open_dates"])

    def is_open(day):
        text = day.isoformat()
        return text in opened or (text not in closed and day.isoweekday() not in data["closed_weekdays"])

    def next_open(day):
        while not is_open(day):
            day += DAY
        return day

    def period_end(first, length):
        return next_open(first + (length - 1) * DAY)

    today = date.fromisoformat(data["today"])
    loans, late = [], []
    for loan in data["loans"]:
        kind = data["kinds"][loan["kind"]]
        reserved = date.fromisoformat(loan["reserved"]) if loan["reserved"] else date.max
        due = period_end(date.fromisoformat(loan["borrowed"]), kind["days"])
        renewals = 0
        for request in sorted(map(date.fromisoformat, loan["requests"])):
            if request > due:
                continue
            if renewals >= kind["max_renewals"]:
                continue
            if reserved < request:
                continue
            renewals += 1
            due = max(due, period_end(request, kind["renewal_days"]))

        last = today
        if loan["returned"]:
            last = next_open(date.fromisoformat(loan["returned"]))
        overdue = sum(is_open(due + n * DAY) for n in range(1, (last - due).days + 1))
        if overdue <= data["grace"]:
            overdue = 0
        if loan["returned"] and overdue:
            late.append((last, loan["member"], overdue))
        loans.append({"due": due.isoformat(), "renewals": renewals, "overdue": overdue})

    until = {}
    for checked_in, member, days in sorted(late):
        begin = max(checked_in, until.get(member, checked_in))
        until[member] = begin + days * DAY
    ranking = sorted(until.items(), key=lambda pair: (-pair[1].toordinal(), pair[0]))
    return {"loans": loans, "suspended": [{"member": member, "until": day.isoformat()} for member, day in ranking]}


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not dict or output.keys() != expected.keys():
        return "not an object with the keys loans and suspended"
    for name, rows in expected.items():
        if type(output[name]) is not list or len(output[name]) != len(rows):
            return f"{name}: not a list of {len(rows)} entries"
        for i, (got, want) in enumerate(zip(output[name], rows)):
            if type(got) is not dict or got.keys() != want.keys():
                return f"{name} {i}: not an object with the right keys"
            for key in want:
                if type(got[key]) is not type(want[key]) or got[key] != want[key]:
                    return f"{name} {i}: {key} is not {want[key]}"
    return None
