"""Follow each loan one calendar day at a time, with an open/closed test per day."""
from datetime import date, timedelta


def solve(data):
    one = timedelta(1)
    weekdays = set(data["closed_weekdays"])
    exceptions = {date.fromisoformat(d): False for d in data["closed_dates"]}
    exceptions.update({date.fromisoformat(d): True for d in data["open_dates"]})
    parse = date.fromisoformat

    def is_open(day):
        return exceptions.get(day, day.isoweekday() not in weekdays)

    def first_open(day):
        return day if is_open(day) else first_open(day + one)

    rows = []
    returns = []
    for loan in data["loans"]:
        rules = data["kinds"][loan["kind"]]
        asked = set(map(parse, loan["requests"]))
        reserved = loan["reserved"] and parse(loan["reserved"])
        due = first_open(parse(loan["borrowed"]) + timedelta(rules["days"] - 1))
        granted = 0
        if asked:
            day = min(asked)
            while day <= due and day <= max(asked):
                free = not reserved or day <= reserved
                if day in asked and granted < rules["max_renewals"] and free:
                    granted += 1
                    new = first_open(day + timedelta(rules["renewal_days"] - 1))
                    if new > due:
                        due = new
                day += one

        stop = first_open(parse(loan["returned"])) if loan["returned"] else parse(data["today"])
        late, day = 0, due + one
        while day <= stop:
            late += is_open(day)
            day += one
        if late <= data["grace"]:
            late = 0
        rows.append({"due": due.isoformat(), "renewals": granted, "overdue": late})
        if late and loan["returned"]:
            returns.append((stop, loan["member"], late))

    ends = {}
    for stop, member, late in sorted(returns):
        start = stop + one
        if member in ends and ends[member] >= start:
            start = ends[member] + one
        ends[member] = start + timedelta(late - 1)
    order = sorted(sorted(ends), key=lambda name: ends[name], reverse=True)
    return {"loans": rows, "suspended": [{"member": name, "until": ends[name].isoformat()} for name in order]}
