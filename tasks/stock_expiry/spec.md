# Stock and expiry dates

A storeroom keeps goods in batches, each with its own expiry date. The planner works through the orders day by day,
decides which batches each order is taken from, and reports what is in stock on the day of the stock count.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write files.

## Input

    {"batches": [{"id": str, "product": str, "received": str, "units": int, "expires": str or null,
                  "held_from": str or null, "held_until": str or null}, ...],
     "orders": [{"product": str, "date": str, "units": int, "min_days": int}, ...],
     "count_on": str, "warn_days": int}

| Field | Meaning |
|---|---|
| `id` | the name of the batch; no two batches have the same one |
| `product` | the product in the batch, or the product ordered |
| `received` | the day the batch arrives |
| `units` | number of units in the batch on arrival, or number of units ordered |
| `expires` | the expiry date printed on the batch, `null` if the goods don't expire |
| `held_from`, `held_until` | a hold on the batch, see below |
| `date` | the day of the order |
| `min_days` | how many days the goods must still keep, see below |
| `count_on` | the day of the stock count |
| `warn_days` | length of the warning period in days |

Dates are text in the form `YYYY-MM-DD`. `expires` can also be a month without a day, in the form `YYYY-MM`. `batches`
and `orders` are in no particular order and may be empty.

Sizes: at most 100 batches and 100 orders. Units run from 1 to 10,000, `min_days` and `warn_days` from 0 to 1,000. All
dates and months are real ones from 2000 to 2099. `id` and `product` consist of 1 to 20 characters from `a` to `z`,
`0` to `9` and `-`.

## Batches

The last day of a batch is the day printed on it. If only a month is printed, it is the final day of that month. A
batch can still be used on its last day.

A batch received on one day can be used for orders from the next day on.

A batch can be put on hold, for example after a complaint. It is on hold from `held_from` until `held_until`:
`held_from` is the first day of the hold, and `held_until` is the day on which the batch is released and can be used
again. If `held_from` is given and `held_until` is `null`, the batch has not been released and stays on hold. If
`held_from` is `null`, there is no hold and `held_until` is `null` too. `held_until` is always later than `held_from`.

## Orders

Orders are handled by date, the earliest first. Orders with the same date are handled in the order in which they are
listed.

An order can use a batch of its product if the batch has arrived as described above, still has units, is not on hold
on the day of the order, and its last day is at least `min_days` days after the day of the order. Batches that don't
expire meet any `min_days`.

These batches are put in sequence by their last day, the earliest first. Batches that don't expire come at the end.
Among batches with the same last day, and among those that don't expire, the one with the fewest units left at that
moment comes first; if that is equal too, the one listed first in `batches`.

To avoid splitting an order, it is taken from a single batch if one of them has enough units left for all of it. If
several do, the first of them in the sequence is used. If none does, the order is taken from the batches in sequence,
using up each one before going on to the next.

An order for more units than all these batches hold together is turned down. It takes nothing from stock.

## Stock count

The count is made at the start of the day `count_on`, before any order of that day is handled. It covers the batches
received before that day. Orders dated `count_on` or later are not handled at all.

Units left in a batch whose last day is before `count_on` are expired. All other units left are on hand, including
those in batches on hold. Units on hand are expiring if the last day of their batch is one of the `warn_days` days
that begin with `count_on` itself.

## Output

    {"orders": [[{"id": str, "units": int}, ...] or null, ...],
     "stock": [{"product": str, "on_hand": int, "expiring": int, "expired": int}, ...]}

- `orders` has one entry per order, in the order in which they are listed in the input. An entry lists the batches the
  order was taken from, in the sequence in which they were used, each with the number of units taken from it.
- The entry is `[]` for an order that was turned down, and `null` for one that was not handled.
- `stock` has one entry for every product that occurs in `batches`, in ascending order of `product`, compared
  character by character by character code. The numbers may be 0.
- `expiring` units are also part of `on_hand`.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
