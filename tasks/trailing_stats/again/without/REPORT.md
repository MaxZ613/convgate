# Report: trailing_stats

Rounds used: 1 of 3. Rereading the spec against both files before the round found nothing more to change, and nothing was
changed after it. Both right solutions pass both graders on all 40 seeds at 5, 20, 50 and 200 inputs, and the
properties hold for them on the plain random inputs. The tool showed no wrong solutions, so no catch rate is known.

## Inputs

92% mix a stretch with a planned mean (samples of one time at `mean - limit` and `mean + limit`) with a stretch of mixed
values. Times, span and restarts share a grid. 3% are tiny or empty, 5% large (up to 200 samples, values to 1,000,000,
times to 2,000,000,000). Each non-empty input gets 4 changes (3 if a size limit is in the way), so 5 inputs are normally
one generated input and all its changes.

## Properties of one output

- Kind 1: shape, exact keys, integers, latest first; kind 2: the times are those of the input.
- Kind 1, bounds: `0 <= missing <= samples`; samples, missing ones and values in a window are no more than there were
  earlier, and grow from one time to the next by no more than the samples taken since; the mean lies in the range of
  earlier values; a mean needs `min_samples`, `max_missing` and a value; a rank lies from 1 to values + 1.
- Kind 1: a rank only with a value and a mean; flagged only with a rank and at least `limit` from the mean.
- Kind 1, samples of one time: same samples, missing and mean; all or none of those with a value ranked; ranks follow the
  values; none unflagged that is as far from the mean as a flagged one; unflagged ones at most `2 * limit - 2` apart.

## Changes (all kind 3)

1. Missing sample added, `min_samples` and `max_missing` one higher: samples and missing grow by one in exactly the windows
   it reaches; mean, rank and flagged stay there.
2. Values negated, times shifted, lists reversed, one sample made null: means negated, flags kept, the two ranks add up to
   the places plus ties. If the sample made null was flagged, later windows stay as they were.
3. Values shifted across zero, lists reversed, `min_samples` 1, `max_missing` and `trim_over` 200: no effect on windows that
   met the old conditions, except that the mean moves along (one off at most, for a half that changes sides of zero).
4. A highest and a lowest value added, `min_samples` two higher, `trim_over` 2, values and `limit` scaled: a mean that was
   not trimmed before is only scaled, ranks go up by the added places.

Missing, mean, rank and flagged are only compared where no sample within `span` before is missing in just one of the two.

## Not caught by an allowed property

- That a window meeting all conditions must have a mean, and that a sample with a value and a mean must have a rank, is not
  checked on one output, because with the opposite direction it would be the spec's rule itself. Changes 1 to 3 cover it
  only where the mistake shows up differently in the two inputs. Always answering null would pass.
- That one lone sample at `limit` or more must be flagged. It is covered only through samples of one time and the changes.
- The exact mean of a window is never worked out, so a wrong mean that behaves the same under all changes would pass.

## Deviations

- A throwaway script in `scratch/` ran a right solution to count how often the inputs reach each edge of the spec.
- I read the tool's code in `convgate/`. I did not open `check.py`. No wrong solutions were written or run.
- Nothing outside this folder was opened, listed or searched, apart from running the named Python.
