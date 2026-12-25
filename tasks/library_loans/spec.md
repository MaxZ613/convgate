# Library loans

A library lends items to its members. The function works out when each loan is due, which renewals it was granted, how far
overdue it is, and which members are suspended because of late returns.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"today": "YYYY-MM-DD", "grace": int,
     "closed_weekdays": [int, ...], "closed_dates": ["YYYY-MM-DD", ...], "open_dates": ["YYYY-MM-DD", ...],
     "kinds": {kind: {"days": int, "renewal_days": int, "max_renewals": int}, ...},
     "loans": [{"member": str, "kind": str, "borrowed": "YYYY-MM-DD", "requests": ["YYYY-MM-DD", ...],
                "reserved": "YYYY-MM-DD" or null, "returned": "YYYY-MM-DD" or null}, ...]}

| Field | Meaning |
|---|---|
| `today` | the day for which the report is made |
| `grace` | how many overdue days are forgiven |
| `closed_weekdays` | the weekdays on which the library is normally closed: 1 is Monday, 7 is Sunday |
| `closed_dates`, `open_dates` | exceptions to the weekdays |
| `days`, `renewal_days` | length of the loan period and of a renewal period in calendar days, for items of this kind |
| `max_renewals` | how many renewals a loan of this kind can be granted |
| `requests` | the days on which the member asked to renew the loan |
| `reserved` | the day on which another member reserved the item, or `null` |
| `returned` | the day on which the member brought the item back, or `null` if it is still out |

`loans` and all lists of dates are in no particular order and may be empty. No list of dates or weekdays has repeats, and no
date is in both `closed_dates` and `open_dates`. A member may have several loans.

No date in `loans` is later than `today`. A `returned` or `reserved` day is never before `borrowed`. Every request is later
than `borrowed` and, if the item was returned, earlier than `returned`. Any of these days may be a day on which the library
is closed, because members can use its website and its lending machine and return box at all times.

Sizes: at most 60 loans with at most 10 requests each, 1 to 6 kinds, at most 6 closed weekdays, at most 40 dates each in
`closed_dates` and `open_dates`. `days` and `renewal_days` are from 1 to 100, `max_renewals` and `grace` from 0 to 10. All
dates are real calendar dates in the years 2000 to 2099, and those in one input are at most 400 days apart. Members and kinds
have 1 to 12 characters, all of them letters `a` to `z`.

## Open days

The library is closed on the dates in `closed_dates` and on the weekdays in `closed_weekdays`, except on the dates in
`open_dates`. All other days are open days.

## Due date

The day of borrowing is the first day of the loan period, and the item is due on the last day of the period. If that is not
an open day, the item is due on the next open day after it.

## Renewals

Requests are handled one after the other, earliest first. A request is granted unless one of these holds:

- it was made after the due date that applies at that time;
- the loan has already been granted `max_renewals` renewals;
- the item was reserved on an earlier day than the request. A reservation made on the same day does not stand in the way.

A refused request changes nothing, and it is not counted as a renewal.

When a request is granted, a renewal period begins, with the day of the request as its first day. The item is now due on the
last day of that period, or on the next open day after it if that is not an open day. If this would be earlier than the due
date the loan already had, the loan keeps the due date it had; the renewal is still counted.

## Overdue days

An item is checked in on the day it is returned. If the library is closed on that day, it is checked in on the next open day,
even if that is later than `today`.

The overdue days of a loan are the open days after its due date, up to and including the day of check-in. For an item that is
still out, they are the open days after its due date, up to and including `today`.

If a loan has no more than `grace` overdue days, they are forgiven and it has 0 overdue days. If it has more, none of them
are forgiven.

## Suspensions

When an item with overdue days is checked in, its member is suspended for as many calendar days as the loan has overdue days.
The first day of the suspension is the day after check-in. If an earlier suspension of the member is still running on that
day, the new one begins on the day after the earlier one ends instead. A member's items are taken in the order in which they
were checked in. Items that are still out cause no suspension.

## Output

    {"loans": [{"due": "YYYY-MM-DD", "renewals": int, "overdue": int}, ...],
     "suspended": [{"member": str, "until": "YYYY-MM-DD"}, ...]}

- `loans` has one entry per loan, in the order of the input. `due` is the due date after all renewals, `renewals` the
  number of renewals granted and `overdue` the number of overdue days.
- `suspended` has one entry for each member with at least one suspension, whether or not it has begun or is over by `today`.
  `until` is the last day of the member's last suspension. The latest `until` comes first; members with the same `until` are in
  alphabetical order.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
