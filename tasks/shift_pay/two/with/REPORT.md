# shift_pay

Rounds used: 1 of 3. Done: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right
solutions pass on all 40.

## Bugs still getting past (seeds of 40)

| | targeted at 20 | hardened at 20 | either at 200 |
|---|---|---|---|
| minute_totals | 1 | 2 | 0 |
| the six others | 0 | 0 | 0 |

At 5 inputs (one generated input and its changes) hardened still lets through: overtime_scope 21, holiday_in_the_limit 21,
minute_totals 18, entries_listed 10, highest_extra 4, break_limit 0, site_offset 0.

## Properties

`check`
- kind 1: list, keys and types; strict order by week and employee; employees named are those with shifts; week is a Sunday
  that a shift of the employee reaches into; paid_minutes at least 1; overtime at most the paid minutes over the limit.
- kind 1: pay can be reached by whole percentages; pay not below the rate plus overtime_percent for overtime minutes; pay not
  above the rate with the highest percentage (not used when all percentages are 0).
- kind 2: paid minutes over all weeks equal the clocked ones, less at most one break per shift.

`changes` / `compare`, all kind 3, up to four changes per input
- same paid minutes, other shifts: breaks clocked out, shifts cut into pieces too short for a break, reordered. No effect.
- same site time, other clock: other offset with UTC times moved against it, whole weeks moved, other rates, idle employee and
  unworked holidays added. Weeks move along, minutes stay, pay is proportional to the rate up to the one rounding.
- short shifts added: at most 60 minutes, inside one day and one part of it (night or day). Its minutes are paid in its week,
  nothing else changes; overtime and pay grow as the spec says for a holiday, a night, or minutes after the limit.
- other limit and percentages: paid minutes stay, overtime follows the limit, pay moves in the known direction.

## For the reviewer: closest to the line

- "short shifts added" fixes the growth of paid_minutes, and in the clear cases of overtime and pay, using kind 3's exception.
- "other limit and percentages" with limit 0 says that all paid minutes of a week without a holiday are overtime.
- The pay bounds of `check` meet when all paid minutes are overtime and overtime_percent is the highest. The bounds on the total of
  paid minutes meet when break_minutes is 0.

## What no allowed property could catch

Nothing in set A. By reasoning only, not tried: an overtime count that is off on certain inputs but moves correctly with the limit and
with added shifts is only bounded, not fixed, in weeks with a holiday.

## Deviations and checks

- No wrong solution was written, and set A was run only by the round.
- `scratch/stress.py` ran the right solution minute_by_minute on 500 extreme, 600 plain and 1500 targeted inputs with their
  changes: every property held, every changed input was allowed, and no input was altered.
- Inputs that need more than 100 pieces, or have no room for a shift, get fewer changes.
- Nothing outside this folder was opened, listed or searched, apart from running the Python named in the brief. The project's
  and the user's CLAUDE.md were in my context from the start; they hold no solutions or truth inputs.
