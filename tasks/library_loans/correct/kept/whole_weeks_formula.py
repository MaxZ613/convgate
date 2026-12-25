"""Count open days by whole weeks plus the rest, corrected for the exceptions, without visiting each day."""

from datetime import date, timedelta
from itertools import groupby


class Library:
    def __init__(self, data):
        self.weekdays = {n for n in range(1, 8) if n not in data["closed_weekdays"]}
        self.closed = {date.fromisoformat(d) for d in data["closed_dates"]}
        self.opened = {date.fromisoformat(d) for d in data["open_dates"]}
        # Exceptions that make a difference: +1 for an extra open day, -1 for an extra closed one.
        self.changes = {d: 1 for d in self.opened if d.isoweekday() not in self.weekdays}
        self.changes.update({d: -1 for d in self.closed if d.isoweekday() in self.weekdays})

    def is_open(self, day):
        return (day.isoweekday() in self.weekdays) + self.changes.get(day, 0) == 1

    def open_on_or_after(self, day):
        while not self.is_open(day):
            day += timedelta(days=1)
        return day

    def open_days_between(self, after, last):
        """The number of open days later than `after`, up to and including `last`."""
        if last <= after:
            return 0
        weeks, rest = divmod((last - after).days, 7)
        count = weeks * len(self.weekdays)
        count += sum((last - timedelta(days=n)).isoweekday() in self.weekdays for n in range(rest))
        return count + sum(change for day, change in self.changes.items() if after < day <= last)


def due_and_renewals(loan, kind, library):
    def end_of(first_day, length):
        return library.open_on_or_after(first_day + timedelta(days=length - 1))

    due = end_of(date.fromisoformat(loan["borrowed"]), kind["days"])
    granted = 0
    for text in sorted(loan["requests"]):
        day = date.fromisoformat(text)
        reserved_before = loan["reserved"] is not None and loan["reserved"] < text
        if day <= due and granted < kind["max_renewals"] and not reserved_before:
            granted += 1
            new_due = end_of(day, kind["renewal_days"])
            if new_due > due:
                due = new_due
    return due, granted


def solve(data):
    library = Library(data)
    loans = []
    returns = []
    for loan in data["loans"]:
        due, renewals = due_and_renewals(loan, data["kinds"][loan["kind"]], library)
        if loan["returned"] is None:
            end = date.fromisoformat(data["today"])
        else:
            end = library.open_on_or_after(date.fromisoformat(loan["returned"]))
        overdue = library.open_days_between(due, end)
        if overdue <= data["grace"]:
            overdue = 0
        loans.append({"due": str(due), "renewals": renewals, "overdue": overdue})
        if loan["returned"] is not None and overdue > 0:
            returns.append((loan["member"], end, overdue))

    suspended = []
    for member, group in groupby(sorted(returns), key=lambda r: r[0]):
        free_from = date.min
        for _, check_in, days in group:
            begin = max(check_in + timedelta(days=1), free_from)
            free_from = begin + timedelta(days=days)
        suspended.append({"member": member, "until": str(free_from - timedelta(days=1))})
    suspended.sort(key=lambda s: s["until"], reverse=True)
    return {"loans": loans, "suspended": suspended}
