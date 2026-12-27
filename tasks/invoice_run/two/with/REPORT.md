# invoice_run: report

**Rounds used:** 1 of 3. The round caught every bug of set A, so the files of round 1 count.

**Bugs that get past (seeds of 40):** at 20, 50 and 200 inputs none, for both graders. Both right solutions pass on all 40.
At 5 inputs (targeted / hardened): classes_listed 1/1, credit_customer_discount 0/4, invoice_order 0/0, minimum_base 1/2,
tier_edge 1/15, top_up_use 4/7, whole_line 0/4.

## Properties

`check`, on one output:
- one object per invoice, stated keys, integers, no repeats, known ids (kind 1)
- order: customers, newest first, same day in input order (kind 1)
- tax classes: strictly alphabetical, every class of a line, the top-up's class, no other (kind 1)
- top-up not negative; net at least the minimum unless all lines are credit lines (kind 1)
- total = net + taxes (kind 2)

`changes` / `compare`; "same amounts" is always made, plus 3 of the other 5 at random:
- same amounts: new order, new product names, unused customer and tax class, tier bounds moved past no volume, other discounts
  for tiers that hold no volume. No effect (kind 3)
- higher minimum: no effect on credit-only invoices or on the subtotal; the top-up and its tax grow with it (kind 3)
- full tax, all rates 100 %: taxes add up to net (kind 2); net, top-up and classes stay; the tax scales to within a cent and is
  never short by half a cent or more (kind 3)
- credit line, an added one at 10000 cents a unit: net changes by its own net amount only (kind 3)
- no own discount: subtotal scales to within a cent per line; on a single line not short by over half a cent, halves even (kind 3)
- no volume discount: no effect on credit-only invoices, never lowers a subtotal; a single line without a customer discount loses
  the rounded share of some tier in the table (kind 3)

For the reviewer, the closest to the line:
- "Same amounts" adds up volumes, only to choose bounds that can move without effect.
- The rounding rules for tax and for the customer discount on a single line pair a one-cent bound with a half-cent bound on
  one side. They leave two values open in some cases and one in others. They are separate statements, so one can be struck alone.
- The class rules in `check` are three separate statements, but together they fix which classes are listed (not the taxes).

## What no allowed property could catch

Nothing in set A. Expected gaps, by reasoning only, not tested:
- Rounding of the two discounts on invoices with several lines is only checked to a cent per line.
- Always rounding a tax or a customer discount up is within the bounds.
- A volume discount rounded wrongly is only seen on single-line invoices of customers without a discount.
- A wrong tier rule that is wrong in the same way before and after "same amounts" would pass.

## Deviations

- Besides the tool, `scratch/wide.py` ran the two right solutions in process on 3000 wide-ranging and 1000 targeted inputs
  (seeds 5000 and up): no false alarm, no input that isn't allowed. No wrong solution was run outside the round.

## Anything seen outside this folder

No file outside was opened. One command's long output was saved by the agent harness outside this folder; I did not open that
copy and printed the files again from here. The project's CLAUDE.md and the user's global one were in my context from the start.
