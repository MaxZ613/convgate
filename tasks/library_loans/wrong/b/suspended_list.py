"""Wrong: members whose last suspension is over before `today` are left out of the list."""

from bisect import bisect_left, bisect_right
from datetime import date


def number(text):
    return date.fromisoformat(text).toordinal()


def text(day):
    return date.fromordinal(day).isoformat()


def solve(data):
    today = number(data["today"])
    closed = {number(d) for d in data["closed_dates"]}
    opened = {number(d) for d in data["open_dates"]}
    first = min([today] + [number(loan["borrowed"]) for loan in data["loans"]])
    # A period ends at most 99 days after today; 40 closed dates can shut at most 40 weeks after that.
    open_days = [
        day
        for day in range(first, today + 100 + 7 * 42)
        if day in opened
        or (day not in closed and date.fromordinal(day).isoweekday() not in data["closed_weekdays"])
    ]

    def open_from(day):
        return open_days[bisect_left(open_days, day)]

    report = []
    late = []  # (check-in, member, days)
    for loan in data["loans"]:
        kind = data["kinds"][loan["kind"]]
        due = open_from(number(loan["borrowed"]) + kind["days"] - 1)
        renewals = 0
        for request in sorted(map(number, loan["requests"])):
            if request > due or renewals == kind["max_renewals"]:
                break  # neither of these can change any more
            if loan["reserved"] is not None and number(loan["reserved"]) < request:
                break
            renewals += 1
            due = max(due, open_from(request + kind["renewal_days"] - 1))

        until = today if loan["returned"] is None else open_from(number(loan["returned"]))
        overdue = max(0, bisect_right(open_days, until) - bisect_right(open_days, due))
        if overdue <= data["grace"]:
            overdue = 0
        if overdue and loan["returned"] is not None:
            late.append((until, loan["member"], overdue))
        report.append({"due": text(due), "renewals": renewals, "overdue": overdue})

    last_day = {}
    for check_in, member, days in sorted(late):
        last_day[member] = max(check_in, last_day.get(member, 0)) + days
    ranking = sorted(last_day.items(), key=lambda item: (-item[1], item[0]))
    return {"loans": report, "suspended": [{"member": m, "until": text(d)} for m, d in ranking if d >= today]}
