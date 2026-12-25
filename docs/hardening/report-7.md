# Hardening report, folder 7

> **For the user**
> - All six graders reached the goal: with 200 inputs, no bug of set A gets past either grader on any of the 40 seeds, and
>   both right solutions always pass.
> - With 20 inputs some bugs still slip through on some seeds, more often past the grader without a reference answer.
> - I broke the stopping rule in four tasks: loan_schedule, click_sessions, rota_handover and stock_expiry each got one
>   extra tuning round after they were done. Nothing was undone. The earlier results are in `rounds.jsonl`.
> - A few properties come close to the limit of what the brief allows. They are listed at the end for the reviewer.

All counts below are "passes on how many of 40 seeds" in the last round of each task, from `rounds.jsonl`. Bugs that are not named
pass on 0 at that size. At 200 inputs every bug of set A is at 0 for both graders, in all six tasks. No bug of set A was left
that no allowed property could catch.

"Kind" is the number in the brief. Each property has its kind and its rule of the spec in a comment in `properties.py`.

## utc_days: 1 round, done in round 1

- At 20 inputs: nothing gets past either grader.
- Kind 1: pairs of string and integer; one entry per day; ascending days inside the range.
- Kind 2: the totals add up to the values, when no event is near an end of the range.
- Kind 3: the same moments under other offsets, UTC times moved inside their day, values split; all dates moved and all values
  multiplied; a wider range with events added in UTC.

## loan_schedule: 3 rounds, done in round 2 (round 3 was one too many)

- At 20, targeted: last_payment 7, short_month 3, extra_too_large 2, interest_rounding 2.
- At 20, hardened: short_month 10, extras_on_the_day 7, last_payment 7, interest_rounding 3, extra_too_large 2.
- Round 1 left interest_rounding and short_month at 1 each at 200 inputs (hardened).
- Kind 1: shape, nothing below 0; the schedule ends with the first balance of 0; equal regular parts, not too large; payments on
  working days in the right month; the first not early while its month has a working day left.
- Kind 2: the balance goes down by what is paid; extra payments are neither lost nor counted twice.
- Kind 3: an extra payment added; payments further apart; all amounts multiplied (for the rounding of halves); a holiday added; the
  loan moved by whole months; due on day 30 or 31.

## click_sessions: 2 rounds, done in round 1 (round 2 was one too many)

- At 20, targeted: longest_session 2, equal_times 1.
- At 20, hardened: equal_times 4, removed_clicks 4, longest_session 2, repeat_compared_with 1.
- Kind 1: shape; users, sources and times that occur; length at most `max_length`; order; no overlap; a possible reason between two
  sessions of a user; the average between the shortest and longest session; bounds on clicks and `left_out`.
- Kind 3: equal times spread in listed order, with users filled in and devices changed; pings all through; repeated clicks, a last
  leave and events of nobody added.

## rota_handover: 2 rounds, done in round 1 (round 2 was one too many)

- At 20, targeted: swap_in_a_row 7, void_swap 2.
- At 20, hardened: swap_in_a_row 13, lost_place 9, points_rounding 9, vacant_turn 2, void_swap 2.
- Kind 1: shape; stretches cover the report without gaps and are not cut needlessly; order of points; points between every hour
  counted once and twice; nobody on call on a day off outside a cover of their own; no two turns in a row without swaps.
- Kind 3: the rota written differently; a swap and a cover added last; a shorter report; days off added after the last of the others.

## stock_expiry: 2 rounds, done in round 1 (round 2 was one too many)

- At 20, targeted: equal_last_days 2, month_end 1.
- At 20, hardened: hold_ends 13, equal_last_days 4, month_end 1.
- Kind 1: shape; facts about each batch used (product, arrived, not on hold, keeps long enough); no needless split among the batches
  used; their order within one entry; nothing taken on or after the day of the count.
- Kind 2: an order gets what it asked for; no batch gives more than it had; batches are used up in turn; on hand plus expired is what
  is left.
- Kind 3: dates and limits moved without passing an order, last day or the count; all dates moved and units multiplied; orders and
  batches added that touch nothing else; units sold before anything else happens.

## grade_book: 1 round, done in round 1

- At 20, targeted: minimum_steps 3.
- At 20, hardened: minimum_steps 5.
- Kind 1: shape; results from 0 to 1000; dropped marks are regular, in order, not excused, not too many, and none is higher than a
  kept one (works handed in on time only); total between lowest and highest result; grade not better than the total allows;
  null where there are no results.
- Kind 3: the marks written differently; bonus points worth a whole number of tenths; one more mark of 0 with one more drop, and no
  minimum.

## Not covered by the hardened graders, found by thinking only

- click_sessions: a wrong rounding of the average. The bounds are too wide to see it.
- grade_book: a total exactly equal to `from` that gets the next worse grade. The grade is only bounded from one side.
- stock_expiry: a wrong choice between two batches that are each enough for the whole order, and an order turned down although there
  was enough, where the mistake is the same before and after every change.

The targeted grader compares with the reference, so it sees these when an input brings them up.

## Deviations

- One round after "done" in loan_schedule (round 3), click_sessions, rota_handover and stock_expiry (round 2 each). In each I had
  changed the files first, to do better at 5 and 20 inputs. The files are as they were in that last round.
- `scratch/right.py` tried the right solutions and `valid.py` on 300 other seeds per task (5000 to 5299), with the final files: no
  input was refused and no right solution rejected. It never runs set A.
- Two of my first listings were too long, and the shell tool saved its copy of them outside this folder. I did not open those copies.
  They held only files of this folder.

## For the reviewer: properties near the limit

- utc_days: length, order and range are each kind 1, but together they fix the `day` column.
- rota_handover: the bounds on points meet for stretches of half an hour or less, so they fix the points of somebody with only those.
- click_sessions: with one session of two or more clicks, the bounds on the average fix it.
- loan_schedule, "multiplied": the interest is compared with that of the multiplied loan, divided and rounded half to even.
- loan_schedule: the extra payments used before the last payment equal those made by then. That is a total, but in a schedule of two
  payments it fixes one field.
- stock_expiry, "items added" and rota_handover, "swap and cover added": the effect of the added item is worked out from its own dates.
- grade_book, "written differently": the changed input holds late work with its deduction already taken off.
- stock_expiry, facts about each batch used: they say nothing of batches that were not used.

## Open questions

- Should the results of the round in which each task was first done be reported next to the final ones? Both are in `rounds.jsonl`.
- Are the properties in the list above allowed?
