# invoice_run: hardening report

**Rounds used:** 1 of 3. In round 1 every bug of set A passed on 0 of 40 seeds at 200 inputs for both graders, and both right solutions
passed on all 40. The files were not changed after it.

## Set A: seeds (of 40) on which a bug gets past, round 1

| bug | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| classes_listed | 0 | 0 | 0 | 0 |
| credit_customer_discount | 0 | 0 | 0 | 0 |
| invoice_order | 0 | 0 | 0 | 0 |
| minimum_base | 0 | 0 | 0 | 0 |
| tier_edge | 1 | 0 | 9 | 0 |
| top_up_use | 0 | 0 | 0 | 0 |
| whole_line | 0 | 0 | 3 | 0 |

At 50 inputs only tier_edge still gets past, on 3 seeds of the hardened grader.

## Properties

`check`
- Kind 1: shape, keys and integer types; the ids are those of the input; customer order, newest first, input order on the same day.
- Kind 1: tax classes sorted without repeats; each class on a line listed; the minimum's class listed with a top-up; no others.
- Kind 1: top-up not negative; net at least the minimum if there are goods; subtotal between the gross credits and the gross goods.
- Kind 2: total is net plus the taxes.

`changes` and `compare` (up to 4 changes per input, drawn from 6 slots, two of them "lines")
- lines, kind 3: added lines (a refund, lines that cancel, a pair with exact half-cent discounts, a free line) move the subtotal by
  their gross less their discount; all lines again under new product names double it, and double each tax to within a cent.
  Lines, customers and tax rates are also reordered.
- tiers, kind 3: new discounts in tiers an invoice doesn't use leave it unchanged.
- minimum, kind 3: a higher minimum leaves credit-only invoices, subtotals and other classes' taxes unchanged; an existing
  top-up rises by the same amount, a new one by at most that.
- rates, kinds 2 and 3: at 100 % the taxes add up to net; at 50 % they are about half of it, and rounding a half never makes them smaller.
  Net, top-up and listed classes stay; each tax moves in proportion to its rate, to within a cent.
- customers, kind 3: halving the part left after the customer discount halves the subtotal, within rounding; others stay.

## For the reviewer: closest to the line
- `tiers` works out each product's volume and tier to decide which invoices are untouched. It works out no output field.
- `lines` computes the exact discount of the added lines only, never of the lines already there.
- `rates` at 100 %: with one tax class, "the taxes add up to net" fixes that tax relative to the net in the same output.

## What no allowed property here catches (by reasoning, not tested)
- One-cent differences from not rounding the volume discount before the customer discount, when both are above 0.
- The rounding of a volume half-cent when the customer discount isn't 0, and of tax halves on invoices mixing goods and credits.
- That net equals the minimum exactly when there is a top-up. It was left out because it would pin net; the minimum change covers part of it.
  The targeted grader compares with the reference answer, so it can see all three when an input reaches them.

## Checks and deviations
- The properties also held for the right solutions on 6000 wide-ranging inputs (15849 changed inputs), with every changed input
  allowed (`scratch/fuzz.py`, each input tried with one of the two solutions, before the last edit to the generator only).
- `scratch/cover.py` counts how often the generator reaches situations such as tier edges and half cents. It works out amounts itself;
  neither file uses it. Both scripts ran right solutions or no solution, never a wrong one.
- `check.py` was read, as the brief allows; nothing was imported or copied from it.
- No other deviations. Nothing outside this folder was opened, listed or searched, apart from running the Python named in the brief.
