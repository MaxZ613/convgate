# trailing_stats: report

Rounds used: 1 of 3. At 200 inputs every bug of set A passes on 0 of 40 seeds for both graders; both right solutions pass on 40 of 40.

Bugs that still get past, out of 40 seeds:

| bug | targeted, 20 | hardened, 20 | targeted, 200 | hardened, 200 |
|---|---|---|---|---|
| flag_limit | 3 | 3 | 0 | 0 |
| minimum_count | 1 | 24 | 0 | 0 |
| restart_boundary | 0 | 6 | 0 | 0 |
| restart_ignored | 0 | 10 | 0 | 0 |
| tied_rank | 0 | 5 | 0 | 0 |
| output_order, own_time_in_window | 0 | 0 | 0 | 0 |

At 50 inputs, minimum_count still gets past the hardened grader on 14 seeds and restart_ignored on 1.

## Properties

One output (`check`):
- Kind 1: length, keys, types, order by time; missing between 0 and samples; a mean only with enough samples, few enough missing and
  a value (one direction only); mean within the range of all values; no rank without a value or mean, no flag without a rank;
  rank from 1 to the number of values + 1; first and last place agree with the mean; an unflagged sample is closer than `limit`
  (one direction only); flagged samples are farther from their means than unflagged ones.
- Kind 1, samples of one time: same samples, missing and mean; all valued ones have a rank or none; ranks follow the values;
  unflagged values less than 2 * limit apart; no flagged value between unflagged ones.
- Kind 2: the times are those of the samples; from one time to the next a window gains at most that time's missing and valued samples.

Changed inputs (kind 3), 3 of these 10 per input, chosen at random:
- `scaled`: values times -k, limit times k, later, new order (rounding, ranks from both ends, flags).
- `edge`: missing samples added at the window's start (or the restart that cuts it), just before it, and at t.
- `filler`: a missing sample before all others, min_samples and max_missing one higher.
- `blank`: one value taken away; no effect on others if it was flagged.
- `stretched`: a highest value raised, a lowest lowered; trimmed means stay.
- `trim`: another trim_over; matters only for window sizes between the two.
- `needs`: min_samples 1, max_missing 0 or 200.
- `probes`: highest, lowest and missing samples added at the latest time.
- `restart`: a restart added at a sample's time; samples up to then keep their windows.
- `cut`: all samples before a restart taken away; later entries stay.

## For the reviewer: closest to the line

- "Unflagged means closer than limit" uses the output's mean. It is a bound in one direction; the other direction is not checked.
- `edge` and `filler` use where a window starts, but only to place the added samples and say which entries they reach.
- `needs` says that a window with a sample and none missing has a mean, for the changed min_samples and max_missing.

## What no allowed property could catch

Nothing in set A. By design, no property states exactly when a window is usable or a sample is flagged, or what `samples`, `missing`,
`mean` or `rank` must be. An error that respects all bounds and changes in step with every change above would get past.
Comparisons that depend on flags stop at the first time where the two outputs flag different samples.

## Deviations and things seen outside

- `scratch/stress.py` ran one right solution through all properties on 10,000 generated inputs (targeted, random, small dense
  ones with extreme settings): no rejection and no changed input that isn't allowed. No wrong solutions were written or run outside the round.
- I read `check.py`, with its reference answer, since the brief lists it. The properties don't import or copy it.
- I opened nothing outside this folder. The repository's CLAUDE.md (general rules of the project, no solutions) was in my context from the start.
