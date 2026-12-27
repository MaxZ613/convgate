# trailing_stats

**Rounds used:** 1 of 3. The tool's condition is met: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders,
and both right solutions pass on all 40. Nothing was changed after the round.

## Bugs that still get past, on how many of 40 seeds

| Bug | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| flag_limit | 7 | 0 | 21 | 0 |
| minimum_count | 2 | 0 | 14 | 0 |
| output_order | 0 | 0 | 0 | 0 |
| own_time_in_window | 0 | 0 | 0 | 0 |
| restart_boundary | 0 | 0 | 6 | 0 |
| restart_ignored | 2 | 0 | 2 | 0 |
| tied_rank | 0 | 0 | 11 | 0 |

At 50 inputs flag_limit (9), minimum_count (6) and tied_rank (2) still pass the hardened grader on some seeds, and flag_limit (2) the targeted one.

## Properties

`check`, all kind 1: shape and types; times latest first; missing between 0 and samples; samples at most the number taken during
the span, and at most the number taken since each earlier restart; missing at most the earlier null or flagged samples; a mean
only with what a usable window needs, and inside the range of earlier values; no rank for a null value or without a mean, no
flag without a rank; rank within the places there are; at one time the same window, no later place for a higher value, and
equal entries for equal values.

`changes` and `compare`, all kind 3. Each input gets 4 of the 9, picked at random:

- same: times scaled and moved, new order, restarts at the first and last sample time, one more sample at the last time
- negated: mean changes sign, flags stay, the two ranks have a least sum
- doubled: values and limit; mean doubles up to rounding, halves of two values go to zero
- shifted: one number added to all values; mean moves along, except a half that passes zero
- usable: min_samples and max_missing one higher; only windows exactly at these numbers change
- levels: trim_over and limit one higher; only windows and samples exactly at these numbers change
- longer: span one longer; a window gains only the samples at its new start
- emptied: an outlying value becomes null; no effect on others if it was flagged, and samples never changes
- stretched: one highest value raised or one lowest lowered; trimmed means and other ranks stay

There is no kind 2 property. Entries are compared only where no sample in reach is missing in just one of the two answers.

## What no allowed property could catch

- Nothing in set A. One gap was left on purpose: an answer that never gives a rank to some kind of sample, though the window is
  usable. Saying when a rank must be there would repeat the spec's condition exactly. The targeted grader sees it.

## For the reviewer: closest to the line

- `check` bounds samples by the span and by each restart from above only; no property gives the lower side.
- usable, levels and longer state exactly which entries change. They rely on the exception for a change whose whole effect the
  spec states. levels does this from the reported mean and the sample's value, usable and longer from the reported counts.

## Deviations and other notes

- None from the brief. A script in `scratch/` ran only the two right solutions, on 6,000 inputs across the allowed ranges and
  3,000 of my own: every changed input was allowed, `data` stayed as it was, and no property rejected them.
- I read all of set A, `check.py` and part of the tool's code, all in this folder. No wrong solution was written, or run outside
  the round.
- My session started with the project's CLAUDE.md in its context (general rules and commands, nothing about hidden solutions).
  I opened nothing outside this folder.
