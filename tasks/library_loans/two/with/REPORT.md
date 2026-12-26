# library_loans

Rounds used: 1 of 3. Every bug of set A was caught at 200 inputs on all 40 seeds by both graders; both right solutions always pass.

## Bugs that still get past (seeds of 40)

| bug | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| exceptions_misread | 0 | 0 | 4 | 0 |
| first_day_uncounted | 0 | 0 | 2 | 0 |
| overdue_day_count | 0 | 0 | 0 | 0 |
| renewal_base | 0 | 0 | 1 | 0 |
| renewal_count | 0 | 0 | 3 | 0 |
| renewal_shortens | 1 | 0 | 1 | 0 |
| suspension_chain | 0 | 0 | 1 | 0 |

At 50 inputs the hardened grader still misses exceptions_misread on 1 seed.

## Properties

One output (`check`):
- Kind 1: keys, types, one entry per loan; due on an open day; due not before the last day of the loan period, and not later
  than any period's end by more than a loose bound on a run of closed days; renewals at most `max_renewals`, the requests, the
  requests up to the due date, and those up to the reservation; overdue 0 or above grace, and at most the calendar days since
  the due date (one more if returned on a closed day); suspended sorted, without repeats, and naming the members with late returns.
- Kind 2: a member's last `until` leaves room for all overdue days after the first return, and is not later than a loose bound.

Changed inputs (`changes`, `compare`), all kind 3; each input gets up to 4 of these 7, in random order:
- moved: all dates shifted, weekdays renumbered, all lists reversed.
- no effect: closed dates on closed weekdays, open dates on open days, refused requests, harmless reservations.
- asked again: one later request per loan; a refused one changes nothing, a granted one is counted and never shortens.
- a day later: today and all returns one day later; one more open day is one more overdue day.
- opened / closed (one of the two): one day of the calendar changes.
- copied: each member's last return twice; the second suspension follows the first.
- someone else: all but the last return of a member go to a new member.

For the reviewer, the ones closest to the line:
- asked again: a granted request whose period ends on an open day after the old due date makes that day the due date.
- opened: a day opened between the period's end and the due date becomes the due date (loans without requests only).
- someone else: if the earlier suspensions still run at the last return, `until` is their end plus the last loan's overdue days.
- suspended names exactly the members with a late return in the same output (two separate one-way conditions).

## What no allowed property could catch

- No bug of set A. Working out a due date, an overdue count or an `until` for an unchanged input is not allowed, so a mistake
  there shows only if it breaks a bound or reacts wrongly to a change. A mistake that is consistent under all changes gets through.
- A count hidden by grace is only held to "0 or grace + 1" after one more open day.

## Deviations

- None from the brief. `scratch/stress.py` ran only the two right solutions, on 6000 extreme allowed inputs: no false alarm, every
  changed input allowed, `data` never altered. No wrong solution was written, and set A ran only in the round.
- `targeted_inputs.py` has its own short due-date calculation, to place requests and returns near due dates. `properties.py` has none.

Seen outside this folder: no files opened, listed or searched. The project's and the user's CLAUDE.md were in my context
from the start (general rules of the experiment, no solutions or truth inputs).
