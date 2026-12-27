# Report: invoice_run

Rounds used: 1 of 3. Rereading the spec against both files after it found nothing to change. Both right solutions pass on
all 40 seeds at 5, 20, 50 and 200 inputs, and on the plain random inputs.
Extra check (`scratch/stress.py`, right solutions only): 6000 parent inputs, 5000 of them odd or extreme but allowed, and all their
changed inputs. Every changed input was allowed and no property rejected a right solution.

## Inputs
About 8 small invoices each: volumes at a tier bound or one above it, split over lines, prices picked for exact halves, credit
lines, credit-only invoices, free lines, amounts near the minimum, same-day ties. About 6 % are large.
A generated input with 4 changes makes 5 inputs (4 if no customer without a discount buys anything).

## Properties of one output
- Kind 1: shape and integer types; each invoice id once.
- Kind 1: order by customer, newest first, same day in input order.
- Kind 1: tax classes ascending, once each, those of the lines plus that of a top-up.
- Kind 1: bounds: top-up not negative; net not below the minimum if there is a non-credit line; subtotal and taxes within
  the gross amounts.
- Kind 1: all topped-up invoices have the same net; the taxes of one class are consistent with each other over single-class
  invoices (same amount, same tax; sign; not falling).
- Kind 2: total = net + taxes.

## Properties of a change
- `no_effect` (3): other product names on credit lines, credit lines at price 0, new line order, tiers changed only
  for volumes that no product has. Every invoice stays the same.
- `other_share` (3 and 2): tier discounts become 10000 minus themselves; without a customer discount, both subtotals share
  out the gross amounts, with credit lines in full both times.
- `by_line` (3 and 2): copies with one line priced and the rest at price 0 add up to the subtotal; at customer discount d
  and 10000 - d they share out the amount at 0. Splitting credit lines without a discount changes nothing.
- `by_class` (3 and 2): the same per tax class; its tax doesn't depend on other classes; taxes at rate r and 10000 - r share out
  the amount, halves away from zero.
- Both of the last two also move the minimum by a multiple of 10000 (3): credit-only invoices stay the same, a top-up
  moves by the step and its tax by the step's tax, everything else stays.

## For the reviewer: closest to the line
- The three order facts together fix the order; the class-name facts together fix the names.
- `_tiers_elsewhere` adds up volumes to find ones that no product has. It works out no output field.
- The share-out properties use an output amount to see whether an exact half occurs, and then expect or allow one cent.

## What no allowed property catches fully
- The size of a top-up that appears only after the minimum rises is bounded, and tied to other topped-up invoices, but not
  checked by itself.
- Which way an exact half of a discount goes is not told apart when the amount before it is odd (one cent is allowed).
- Discounts of a line with both a volume and a customer discount are checked only through sums, never as values.

## Deviations
None. No wrong solutions were written or run. No network, installs or commits. Nothing outside this folder was opened, apart from
running the Python named in the brief.

Seen from outside without opening it: the project's CLAUDE.md and the user's global one were already in my context at the
start. They describe the study in general (sets A, B and C, freezing) and hold nothing about this task or its wrong solutions.
