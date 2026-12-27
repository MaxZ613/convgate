# library_loans

Rounds used: 1 of 3. Every bug of set A passes on 0 of 40 seeds at 200 inputs for both graders (at 50 too); both right
solutions pass on all 40. The files were not changed after the round.

## Bugs that still get past, seeds of 40

| Bug | targeted, 20 | hardened, 20 | either, 200 |
|---|---|---|---|
| exceptions_misread | 0 | 1 | 0 |
| renewal_count | 2 | 2 | 0 |
| renewal_shortens | 4 | 4 | 0 |
| the other four | 0 | 0 | 0 |

## Properties

Two changes per input at most: `loans added` (lists reversed, exceptions that repeat the weekday rule, copies of loans with
one difference) and `days opened or closed` (1 to 3 days).

One output (`check`):
- kind 1: shape and types; order of `suspended`, no repeats; due on an open day; due not before the loan period ends;
  renewals at most `max_renewals` and the number of requests; overdue is 0 or above `grace`; overdue at most the days from
  due date to return or today; a suspended member has a late return, and a member with a late return is listed;
  `until` at least return + overdue days.
- kind 2: `until` at least the member's first late return + the sum of the overdue days (lower bound).

Changes (`compare`), all kind 3:
- order of lists, redundant exceptions, other loans, items still out: no effect on old rows or suspensions.
- borrowed 1 to 3 days later: same due date if only closed days were skipped, else later.
- one more request: refused, nothing changes; granted, one renewal more, due date never earlier, and the same as that of a loan
  whose own period ends on the same day.
- another return day: no effect on due date or renewals; a day later is one overdue day more if the first day was open, none if closed.
- still out, now returned today: the same overdue days, or one more if today is closed.
- one late return for a new member; the same return twice; a member's last return added to the others: effect on `until`.
- a day opened or closed: effect on due date, overdue days and suspensions.

For the reviewer, the ones nearest to the limit:
- `_first_suspension` gives one value for `until`, from the reported overdue days. It speaks of an added loan.
- `_one_more_request` tests whether the added request is refused, against the reported due date and renewals of the loan without it.
- `_compare_flipped` gives the new due date when a day between the period's last day and the due date is opened.
- in `check`, the two facts on who is in `suspended` together fix the set of names, given the reported overdue days.

## What no allowed property could catch

Nothing in set A. A suspension that is wrong by a constant number of days is caught mainly by `_first_suspension`; if that
is struck, a suspension that starts too late may get through.

## Checks and deviations

- The right solutions also passed a script of mine (`scratch/stress.py`) on 4000 wide random inputs (up to 60 loans, both ends of the
  date range) and 3000 of my own; all changed inputs were allowed.
- Changed inputs have about 56 loans on average, so they are long to read; the generated ones mostly have 4 to 10.
- `check.py` was read, as the brief lists it among the files here; nothing was copied from it.
- No wrong solutions were written, and set A ran only in the round.
- I opened, listed and searched nothing outside this folder. The project's CLAUDE.md files were in my context from the start.
