# invoice_run

Rounds used: 1 of 3. A rereading of the spec against both files before the round found nothing more to change.
Both right solutions pass both graders on all 40 seeds at every size, and the properties on plain random inputs. A scratch
script also ran them on 3000 extreme allowed inputs (sizes, bounds, 0 and 100 % at their limits): no rejection, every
changed input allowed, `data` never altered.

## Inputs

9 to 13 short invoices each (15 % also have three long ones, 2 % have none). They cover volumes at and next to tier bounds,
products split over lines, credit lines of the same product, discounts and taxes at half a cent, subtotals at the minimum
and one cent off, credit-only invoices, more credit than charge, zero prices, zero rates, and ties and mixed customers
in the order. Normally 4 changes per input, 3 if no tier can be altered, so 5 inputs are one generated input and its changes.

## Properties in `check`

- Kind 1: shape and integer types; ids; order of invoices; order, repeats and names of tax classes; top-up not negative;
  subtotal and taxes within the gross amounts; net not below the minimum unless credit-only; credit-only net not positive;
  among invoices with one tax class, equal nets have equal taxes and larger nets no smaller ones.
- Kind 2: total = net + taxes.

## Properties in `compare`

- Invoices added, other minimum. Kind 3: subtotals of the old invoices stay; credit-only invoices stay as they are; a
  top-up moves with the minimum down to 0; only the tax of the minimum's class moves, by the rate within a cent;
  credit lines without discount merged into one change nothing. Kind 2: a line under customer discounts d and 100 % - d
  adds up to the line without one; an invoice split by product, credit lines apart, keeps its subtotal.
- Discounts of some tiers. Kind 3: no effect on invoices with no volume in those tiers; line order has no effect.
- Rest of the tax rates (100 % - r). Kind 3: net, top-up and classes stay. Kind 2: both taxes share out the net, and
  halves away from zero can only add, at most a cent per class.
- Rest of the tier discounts (100 % - d). Kind 3: no effect on credit-only invoices. Kind 2: the two subtotals share out
  the gross amounts, credit lines counted in full both times.

## For the reviewer to weigh

- The tier property adds up volumes to see which tiers an invoice does not use. It never works out a discount or amount.
- Tax class names: separate facts on names together fix which classes are listed, though not their taxes.
- A top-up is compared with the earlier one moved by the change of the minimum (kind 3), never with minimum - subtotal.

## What no allowed property catches, or only weakly

These come from reasoning. No wrong solution was written or run.

- Tax halves on an invoice with several classes of mixed sign: only the sum is seen, so a cent can hide. One-class
  invoices show it. A half to even shows only if both parts round down (odd amount, even whole part); inputs aim at that.
- Discount halves on odd amounts: the two parts may be a cent off either way. Even amounts are exact.
- Volume discounts of customers with a discount of their own: checked within two cents per line, exactly without one.
- A top-up that is taxed apart from the lines of its class: the two roundings differ by a cent at most, seen only when
  the same-class or tax-share property happens to meet such a case. The targeted grader sees it directly.

## Deviations

None. Nothing outside this folder was opened, listed or searched; only the named Python was run. Global and project
instruction files were in my starting context, not opened by me; they hold no solutions or bugs.
