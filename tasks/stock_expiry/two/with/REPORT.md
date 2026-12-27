# stock_expiry: report

**Rounds used: 1 of 3. Done.** At 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right
solutions pass on all 40. The files were not changed after the round.

## Bugs that still get past (seeds of 40)

| Bug | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| equal_last_days | 0 | 0 | 15 | 0 |
| the six others | 0 | 0 | 0 | 0 |

`equal_last_days` also passes the hardened grader on 3 of 40 seeds at 50 inputs.

## Properties

On one output (`check`):

- Kind 1: shape, keys, whole numbers; products of `stock` complete and in order; `expiring` at most `on_hand`.
- Kind 1: an entry names existing batches of the order's product, none twice, in the sequence of their last days.
- Kind 1, one-way bounds: a batch used had arrived the day before, was not on hold, and keeps for `min_days`. They don't say that a
  batch that qualifies must be used.
- Kind 1, one-way bound: in a split order, no batch used had enough units left for all of it (units left are counted from the output).
- Kind 2: units taken for an order are the units ordered; no batch gives more than it had; in a split order, all batches but the
  last end up empty; received before the count = taken + on hand + expired, per product.

On a changed input (`compare`), all kind 3, up to three changes per generated input:

- `extras`: added batches that no handled order can use, and an order listed last, leave the earlier orders as they were; an
  order on `count_on` is null; for two batches of a new product, an order for one unit too many is turned down and one for all
  units uses both up; batches received the day before the count, with last days around the count and the end of the warning
  period, change the stock by exactly their units, and one received on the day of the count changes nothing.
- `newcomers`: one batch is added per product, arriving the day before a chosen order. Earlier orders stay the same; the chosen one
  changes or not by the place of the new batch in the sequence relative to the batch used before.
- `restated`: new names, new listing order (where the spec says it doesn't matter), shifted days, months written as their
  final day and final days as months. The answer must be the same.

Closest to the line, for the reviewer: the one-way bounds, the "had enough" bound on split orders, the two-batch product in
`extras`, and the comparison of places in `newcomers`.

## What no allowed property could catch

- No bug of set A is out of reach.
- By reasoning, not tested: an order wrongly turned down, or served from the wrong one of the batches that were there from the
  start, is not seen on that input itself. It shows only if a change disturbs it, so such mistakes need more inputs. Working out
  which batch is right would be following the spec's steps.

## Deviations and limits

- Besides the tool, a throwaway script (`scratch/look.py`) ran the two right solutions on 6,000 inputs, targeted and plain
  random, some with extreme values. No property rejected them, no changed input was invalid, and `data` was never altered. It
  ran no wrong solution.
- Before the round, `--right` found one mistake of mine in `newcomers` (a split order may use only part of the added batch); fixed.
- Every changed input is one input, so 5 inputs are only two generated ones and their changes.

## Outside this folder

I opened, listed and searched nothing outside it. The project's and the user's CLAUDE.md were in my instructions from the
start; they name the other sets but show none of their contents.
