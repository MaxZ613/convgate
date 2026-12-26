# library_loans

Rounds used: 1 of 3. Right solutions passed 40 of 40 seeds at every size with both graders. Rereading the spec before the
round found nothing to change; the files are unchanged since.

Also tried in `scratch/look.py`: 2500 extreme allowed inputs (up to 60 loans, 400 days, 6 closed weekdays, years 2000 and
2099) and 1500 targeted ones. Both right solutions passed every property, and every changed input was allowed.

## Properties of one output (`check`)

- Kind 1: shape, types, one entry per loan; due on an open day; due no earlier than the end of the loan period, or of the last
  granted renewal period; renewals at most `max_renewals` and at most the requests up to the reservation; overdue is 0 or more
  than `grace`, and at most the calendar days since the due date; suspended names have a returned late item; no repeats; order;
  each suspension ends no earlier than check-in plus its own days.
- Kind 2: a member's suspension covers at least the total of the overdue days of the returned items.

## Changes (all kind 3)

- `loans added` (always): new members get loans that differ in one thing from existing ones.
  - Existing loans and suspensions stay the same.
  - Loan period one day later; periods with the same last day have the same due date.
  - One more request: refused (nothing changes) or granted (counted, due date kept or that of a loan period with the same last day).
  - A reservation equals leaving out the requests after it.
  - Returned a day later, or an item still out returned today.
  - One late item for a new member; one more late item for a member; items without overdue days or still out add nothing.
- `dates moved` (half of the inputs): dates and weekdays shifted, new order, another `grace`, exceptions that say nothing new.
- `one day changed` (the other half): `today` a day later, and one day opened or closed.

## Properties a reviewer may want to look at

- "One late item for a new member" gives `until` = day of return + reported overdue days, on open days only. I count it as an
  added item whose whole effect the spec states. Without it, every suspension ending the same number of days too late passes.
- A granted renewal is compared with the due date of an added loan whose period has the same last day.

## What no allowed property catches

- A due date that is wrong by the same rule everywhere shows only near closed days: with no closed day around, a loan period
  one day too long looks consistent.
- With `grace` above 0, a loan with 0 overdue days only says that there were at most `grace`. A miscount below the limit
  shows only when another grace, day of return or opened day lifts it over the limit.
- A day opened or closed between borrowing and the due date is not compared, because its effect would have to be worked out.

## Deviations

- `targeted_inputs.py` follows due dates with its own small helper, to put requests and returns on the limits. The properties
  don't use it.
- No wrong solutions were written or run, so there is no measure of what the properties catch.

I saw nothing outside this folder.
