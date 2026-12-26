# stock_expiry

Rounds used: 1 of 3. Rereading the spec after it found nothing to change. Both right solutions pass on all 40 seeds, with
both graders, at every size. They also passed about 7,500 other inputs and their changes, 6,000 of them at the edges of
what is allowed (first and last days of the range, empty lists, 100 batches or orders, 10,000 units).

## Properties in `check`

- Kind 1: keys, types, one entry per order; stock products ascending, one each; no negative numbers; expiring <= on_hand.
- Kind 1: nothing is taken for orders dated `count_on` or later; batches exist and are not repeated within an order.
- Kind 1: each batch used has the right product, arrived before the day, keeps `min_days`, and is not on hold that day.
- Kind 1: batches of a split order are in sequence by last day, then fewest units left, then listing.
- Kind 1: a split order used no batch that had enough for all of it.
- Kind 2: parts add up to the order; no batch gives more than it had; a split order uses up each batch but the final one.
- Kind 2: per product, units received before the count = taken + on hand + expired.

## Changes (all kind 3; 4 of the 7 per generated input, chosen at random)

- `rearranged`: new ids and products, other places in both lists; ties keep their order. The answer moves along.
- `days_moved`: arrivals, holds, last days, `min_days`, `count_on`, `warn_days` move to the edge of the range in which every
  comparison in the spec stays the same. Same answer.
- `days_shifted`: all days move by the same number, month ends written as day or month. Same answer.
- `later_orders_removed`: orders handled earlier keep their entries.
- `batches_added`: batches no order can use. Orders stay; the stock grows as the spec states for each added batch.
- `orders_added`: orders for too many units (`[]`) and on or after the count (`null`). Nothing else changes.
- `last_orders_added`: orders after all others of a product, with batches for them. Five probes, separate in the code:
  first (first of several that have enough), whole (no needless split), split, least (fewest left at that moment), equal.

## What no allowed property catches

- An order wrongly turned down, or taken from the wrong single batch, in the original data: stating that directly would
  repeat the spec's rule. It shows only through the changes, so a mistake that needs a rare mix of conditions and is the
  same before and after every change gets past the hardened grader.
- The split of stock into on hand, expiring and expired is likewise only checked through the added batches and moved days.

## For the reviewer

Nearest to the line: `last_orders_added` (above all `least`, which adds two orders in a row) and `batches_added`, which
state the full effect of the added items, though not of the original ones. Each probe can be struck by itself.

## Deviations

- I read `check.py` and the right solutions, which are in this folder. Nothing was copied or imported from them.
- I wrote and ran no wrong solutions, so how much the grader catches is not measured. The round showed only right ones.
- `scratch/stats.py` holds the extra test run.

## Outside this folder

I opened nothing outside it on purpose. One long command output was saved by the harness to its own results folder; I saw
only the preview, which was text of this task. The project's CLAUDE.md was in my context from the start; it describes
the study (sets A, B and C) but no wrong solutions.
