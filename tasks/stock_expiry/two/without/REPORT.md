# stock_expiry: report

Rounds used: 1 of 3. Rereading the spec against both files after round 1 found nothing to change, so its files count.
Both right solutions passed on all 40 seeds at every size, with both graders. There are no wrong solutions here, so how
many mistakes the files catch is not measured.

## Properties in `check`

- Kind 1: keys and types; one entry per order; no part with 0 units; stock names ascending, not repeated, those of the
  batches; no order unhandled on or before the day of a handled one; an entry's batches exist, are of its product, don't
  repeat and follow their last days; `expiring` <= `on_hand`; no batch of a split entry had enough left for the whole order.
- Kind 1, bounds: a used batch arrived before the day of the order, keeps `min_days`, is not on hold that day.
- Kind 2: parts add up to the units ordered; a batch never gives more than it holds; every batch of a split entry but the
  last is used up; taken + on hand + expired = units that arrived before the count (and never more than all units).

## Changed inputs (`changes`, `compare`), all kind 3

1. `new-products`: up to 23 small groups of batches and orders, each of a new product, each with the effect that one
   sentence of the spec states (arrival, last day and `min_days`, no expiry, hold, open hold, out of reach, earliest first,
   fewest left, left at that moment, listed first, single batch, split, turned down, order of dates, `count_on`,
   the edges of expired and expiring). Nothing else may change.
2. `no-use`: batches of the existing products that no order can use (too late, on hold, one day short), orders for too
   much, for an unknown product, or dated `count_on` or later. They only add their own units to the stock.
3. `same-meaning`: days shifted, months written as their final day and back, units scaled, lists reordered where the place
   can't matter, ids and products renamed. The answer changes only in the same way.

## For the reviewer: closest to the line

- The three bounds on a used batch restate conditions of the spec, but one-sided: they never say which batch to use.
- In `new-products` the stated effect is a whole entry of an added order. It is written down by hand from one sentence,
  not worked out from the input; the property is about the change. Two groups need two sentences.
- `_counted` puts the leftover units of an *added* batch in the column the spec names. It is not applied to `data`.
- The total with "arrived before the count" fixes a sum of fields, not one field.

## What no allowed property catches

- Which batch an order must use, or that it should not have been turned down, on the original input itself: that would be
  following the spec's steps. Such mistakes are caught only through the changed inputs, so a mistake that shows only in a
  rare mix of rules inside one product may get past the hardened grader, though not the targeted one if an input hits it.
- `on_hand`, `expiring` and `expired` of the original input, beyond their total and bounds. Same remark.
- State kept between calls, unless it changes an answer within the run.

## Deviations

- None from the rules. No wrong solution was written or run. A throwaway script in `scratch/` ran the two right solutions
  on 1,500 targeted and 1,500 extreme allowed inputs (empty lists, 100 items, dates at both ends of the range, 10,000
  units) and their changes: every changed input was allowed and every property held. It used `check.py` to confirm the
  answers and to count how varied they are; the two files do not use `check.py`.
- The effect of a change travels as JSON inside its name, since `compare` gets nothing else from `changes`.
- An input changed by `new-products` has about 37 more batches, so those are longer to read.

Seen outside this folder: nothing opened, listed or searched. The project's and user's CLAUDE.md were in my context
from the start; they describe the study in general, not wrong solutions of this task.
