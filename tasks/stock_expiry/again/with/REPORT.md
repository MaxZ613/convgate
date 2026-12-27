# stock_expiry: report

**Rounds used: 1 of 3.** Every bug of set A passes on 0 of 40 seeds at 200 inputs for both graders, and both right
solutions pass on all 40. The files are unchanged since that round.

## Bugs that still get past (seeds of 40)

| Bug | targeted, 20 | hardened, 20 | either, 200 |
|---|---|---|---|
| hold_ends | 4 | 7 | 0 |
| equal_last_days | 1 | 1 | 0 |
| handling_order | 1 | 1 | 0 |
| held_stock, month_end, too_large, warning_period | 0 | 0 | 0 |

At 50 inputs only hold_ends gets past (2 seeds, both graders).

## Properties

`check`:
- Kind 1: keys, types, one entry per order, units above 0; stock rows are the products of `batches` in order; expiring <= on_hand.
- Kind 1: an entry that is not null belongs to an order before `count_on`; its batches exist and none is named twice.
- Kind 1 (bounds): a used batch is of the product, arrived earlier, keeps `min_days`, and is not on hold.
- Kind 1: in a split order no batch alone had enough; the batches are in the spec's sequence.
- Kind 2: an entry adds up to the order or is empty; no batch gives more than it had; a split uses up a batch before the next.
- Kind 2: taken + on hand + expired = units that arrived before the count.

`changes` and `compare`, all kind 3, up to 4 changed inputs per generated one:
- `same_answer`: received, hold, last days, `warn_days` and some order dates move to where they make no difference, a printed
  month becomes its final day, lists are reversed (ties keep their order), ids and products are renamed. Same answer.
- `additions`: batches no order can use (each changes the stock by its own units), an order on `count_on` (null), two that are
  too large ([]), and a new product with two batches and an order for exactly both.
- `one_day_batches`: a batch only one order can use, last in the sequence and large enough, or first with one unit.
- `earlier_order_or_day`: per product, either one batch gets extra units that a new first order takes away again, or the
  batch that is first among equal last days gets a last day just before the others.

Closest to the line, for the reviewer: the pair of batches in `additions` (a new product with a stated effect), "a split uses up a
batch" (kind 2), and the bounds on used batches, which read the usability rules in one direction only.

## What no allowed property could catch

Nothing in set A. By reasoning only, not tried: which single batch serves an order is never checked directly, only through
changes, so a wrong choice that reacts to every change in the right way would get past.

## Checks and deviations

- Besides the tool, `scratch/stress.py` ran the two right solutions on 21,000 inputs (wild ones at the edges of the allowed ranges,
  plain random ones and mine) and all their changed inputs: no rejection, no input that isn't allowed, `data` never altered.
- `changes` works out on which days a batch's dates matter, to move them safely. It does not work out any output.
- No wrong solutions were written, and set A was run only by the tool. No other deviations.
- Outside this folder: no file opened, listed or searched. The project's CLAUDE.md was in my context from the start; it describes the
  study in general and shows no solutions.
