# daily_z: report

Rounds used: 1 of 3. The stopping rule was met: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both
right solutions pass on all 40. The two files were not changed after that round.

## Bugs that still get past (seeds of 40)

| set A bug | targeted at 5 / 20 / 50 / 200 | hardened at 5 / 20 / 50 / 200 |
|---|---|---|
| day_total | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| empty_day_scored | 4 / 0 / 0 / 0 | 4 / 0 / 0 / 0 |
| flat_baseline | 2 / 0 / 0 / 0 | 29 / 7 / 0 / 0 |
| gaps_as_zero | 0 / 0 / 0 / 0 | 2 / 0 / 0 / 0 |
| output_days | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| own_day | 0 / 0 / 0 / 0 | 4 / 0 / 0 / 0 |
| sample_deviation | 0 / 0 / 0 / 0 | 7 / 0 / 0 / 0 |

At 20 inputs only flat_baseline gets past, and only the hardened grader (7 of 40). At 200 nothing does.

## Properties

- Kind 1: a list with one entry per day; each entry is null or a finite number.
- Kind 1 (bound): at most (events - 2) entries are numbers.
- Kind 1 (bound): no entry is larger than the sum of all |value| times sqrt(min(lookback, events)).
- Kinds 2 and 3, "repeated baseline": the `lookback` days before a day are repeated once. Over the second copy, the scores add up to 0
  and their squares to n - 1, with n the number of scores in the output; never exactly one score; not all null if that day had a score.
- Kind 3, "same totals": new order, times respelled or moved within the UTC day, values split into events, events added out of
  reach, all dates shifted. No entry changes.
- Kind 3, "scaled and moved" / "mirrored and moved": all totals times k, plus c. Entries stay, or change sign if k < 0.
- Kind 3, "own total up / down twice": the day's own total raised by k and, in a later copy, by 2k. The entry moves the same way in
  equal steps, or stays null.
- Kind 3, "other range": first_day and last_day moved. Days in both ranges keep their entry.

Each input gets the first three changes, and one of the last two at random, where they fit.

For the reviewer: "repeated baseline" is the one closest to the line. It fixes two sums over the output, not any single entry, and takes n
from the output. With exactly 2 totals the two sums leave only the sign of the pair open.

## What no allowed property could catch

Nothing in set A. A baseline with equal totals is only exposed through a change (repeated baseline, own total), since "null exactly when
the totals are equal" would be working the rule out. That is why flat_baseline needs more inputs with the hardened grader.

## Deviations

- A throwaway script, `scratch/look.py`, ran the properties against the reference in `check.py` on 10,000 generated and plain random
  inputs, to see that they hold and that changed inputs are allowed. It ran no wrong solution. Neither of the two files uses `check.py`.
- No wrong solutions were written, and set A was run only in the round.

Nothing outside this folder was opened, listed or searched (only the Python named in the brief was run).
