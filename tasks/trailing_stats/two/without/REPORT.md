# trailing_stats

Rounds used: 1 of 3. The folder holds no wrong solutions, so the round only tried the right ones: both pass both graders on
40 of 40 seeds at every size, and pass on the plain random inputs. After the round, rereading the spec found nothing to
change. A scratch script also ran both right solutions against the properties on 12,000 odd inputs (tiny and huge
times, spans, thresholds, sizes 0 to 200): no rejection, no changed input that isn't allowed.

## Properties

`check`, kind 1 unless noted:
- list of the right length, exact keys, types; latest first; the times are conserved (kind 2)
- missing between 0 and samples; samples at most the number of samples at other times
- a mean only if the window meets the needs (one direction); mean within the range of all values
- a rank only with a value and a mean (one direction); rank from 1 to values + 1
- flagged only with a rank and at a distance of `limit` or more (one direction)
- across entries: no unflagged ranked sample as far from its mean as a flagged one; no unusable window that meets the
  needs at least as well as a usable one
- same time: same samples, missing and mean; all values ranked or none; ranks follow the values
- from one time to the next: missing and not-missing samples grow at most by those taken since, flagged ones as missing

`compare`, kind 3:
- `mirror`: new order of both lists, times shifted, values negated and often scaled with the limit, idle restarts added.
  Counts stay, the mean is negated and scaled (halves towards zero), ranks turn round, flags stay.
- `add`: one sample (missing, far out or a copied value), or a highest and a lowest one, sometimes with a lower `trim_over`.
  Counts grow by the added samples in the window, ranks by the added values not below the own one; the total grows by
  the added values within rounding (also kind 2); a trimmed highest and lowest value leave the mean alone.
- `tighten`: some of the four thresholds moved by one. Only windows or values exactly at a threshold may change.

Entries are compared only if no sample within `span` before them is flagged differently in the two outputs.

## What no allowed property catches fully

- That a window is usable, or a value flagged, is never derived from the input: that would be the spec's rule itself. A wrong
  threshold shows only when `tighten` or `add` crosses it, or when two entries contradict each other.
- The untrimmed mean is tied down only by how it moves; an error that moves in the same way in every changed input would pass.
- Halves rounded away from zero or to even show only in scaled `mirror` inputs, so they need more inputs than most mistakes.

## Points for the reviewer

- `add` decides if the *added* sample is in a window by the spec's window rule. It is applied to the added samples only.
- The `flagged` bound and the comparison between flagged and unflagged entries are each one-directional; together they still
  allow a missing flag at the limit.

Deviations: none. Seen outside this folder: nothing opened; the project's and the user's CLAUDE.md were in my context
from the start (they describe the experiment in general, no wrong solutions).
