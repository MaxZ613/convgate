# shift_pay

Rounds used: 1 of 3. Done: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right solutions
pass on all 40 at every size.

## Bugs that still get past (seeds of 40, round 1)

| bug | targeted at 5 / 20 / 200 | hardened at 5 / 20 / 200 |
|---|---|---|
| break_limit | 11 / 0 / 0 | 11 / 0 / 0 |
| entries_listed | 10 / 0 / 0 | 10 / 0 / 0 |
| highest_extra | 2 / 0 / 0 | 11 / 0 / 0 |
| holiday_in_the_limit | 1 / 0 / 0 | 1 / 0 / 0 |
| minute_totals | 16 / 3 / 0 | 16 / 4 / 0 |
| overtime_scope | 8 / 0 / 0 | 8 / 0 / 0 |
| site_offset | 6 / 0 / 0 | 7 / 0 / 0 |

At 50 inputs none gets past either grader.

## Properties

On every output (`check`):
- Kind 1: list and entry shape, whole numbers, `week` is a Sunday; strict order by week and employee; the employees named are those
  with shifts; an entry's week is touched by a shift of that employee; bounds on paid and overtime minutes; overtime at most the paid
  minutes beyond the limit; pay between the base amount and the base plus the highest percentage.
- Kind 2: all paid minutes together are the clocked minutes less at most one break per shift (exact only if `break_minutes` is 0).

On a changed input (`changes`, `compare`), all kind 3:
- moved: breaks taken off, shifts cut at 00:00, 06:00 and 22:00, pieces moved inside their part of the day. Same answer.
- weeks all overtime or all holiday: limit 0, every other week all holidays. Overtime is all or none of the paid minutes, and each
  minute earns at least the percentage it was given.
- holiday work left out: overtime stays, weeks without holidays stay, the lost pay lies between two percentages.
- rates: rates become multiples of 6000 and the lists are shuffled. Pay is proportional to the rate, rounded once, half up.
- no overtime or holidays: limit 10080, no holidays. Overtime is 0, pay never rises and falls by at most the overtime percentage.

Points for the reviewer:
- "moved" and "holiday work left out" build their inputs with a helper that applies the break rule and the day parts to the shifts.
  It makes inputs only; no output value is worked out from it.
- The pay bounds meet when all three percentages are 0. In "weeks all overtime or all holiday" the lower bound meets the general upper
  bound when the given percentage is the highest one.
- "rates" fixes the original pay, but from the other output, not from the input.

## What no allowed property could catch

Nothing in set A. By reasoning only, not tested: a solution that takes the last minutes of a week as regular time instead of the first
may get past the hardened grader, since every change here keeps the order of work. I don't claim no allowed property could catch it.

## Checks and deviations

- `scratch/stress.py` ran only the two right solutions, on 150 wide allowed inputs (dates at 2000 and 2099, extreme rules, up to 100
  shifts) and 150 targeted ones, with their changes: no rejection, no input that is not allowed, `data` unchanged.
- A first run of it with 1500 of each hit the 2 minute command limit. I stopped it and used 150; it had shown no result.
- No wrong solution was written, and set A was run only by the round.
- "moved" and "holiday work left out" are skipped if they would need over 100 shifts or a date outside 2000 to 2099.
- Outside this folder: I opened, listed and searched nothing. The project's CLAUDE.md files were in my starting context; they
  describe the study in general and show no solutions or graders.
