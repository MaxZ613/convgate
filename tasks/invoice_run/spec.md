# Invoice run

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

An invoice run turns a batch of draft invoices into final amounts: discounts, a minimum charge, tax and totals.

## Input

    {"customers": [{"id": str, "discount": int}, ...],
     "tiers": [{"up_to": int or null, "discount": int}, ...],
     "tax_rates": {tax class: int, ...},
     "minimum": {"amount": int, "tax_class": str},
     "invoices": [{"id": str, "customer": str, "issued": "YYYY-MM-DD",
                   "lines": [{"product": str, "quantity": int, "unit_price": int, "tax_class": str}, ...]}, ...]}

- All money is in whole cents. All discounts and tax rates are in basis points: 10000 is 100 %.
- `customers` holds each customer once. `discount` is the customer's own discount.
- `tiers` is the volume discount table, in increasing order of `up_to`. The last tier always has `up_to` null, which means
  it has no upper bound, and no other tier has. The table has at least one tier.
- `invoices` may be empty. Invoice ids are unique, and `customer` is the id of a customer in `customers`.
- An invoice has at least one line. `quantity` is never 0. A line with a negative quantity is a credit line: it takes back
  goods from an earlier invoice. `unit_price` is 0 or more.
- Lines of one invoice may name the same product several times, also with different prices or tax classes.
- Every tax class named in a line or in `minimum` is a key of `tax_rates`.
- Sizes: at most 20 customers, 6 tiers, 6 tax classes, 40 invoices and 12 lines per invoice. Quantities are from -10000 to
  10000, prices at most 1000000, `up_to` from 1 to 10000, `minimum.amount` from 0 to 1000000, discounts from 0 to 10000
  and tax rates from 0 to 10000. Dates are real calendar dates in the years 2000 to 2099. Ids, products and tax
  classes are made of lowercase letters `a` to `z` and digits, with at least one character.

## Line amounts

A line's gross amount is `quantity * unit_price`. It is negative for a credit line.

### Volume discount

The volume of a product on an invoice is the sum of `quantity` over the lines of that invoice that name the product,
credit lines left out. Each line that is not a credit line gets the discount of the tier its product's volume falls in, on
its whole gross amount. A tier covers the volumes above the `up_to` of the tier before it, up to and including its own
`up_to`.

Credit lines get no volume discount.

### Customer discount

The customer's own discount applies to every line, credit lines included. It is worked out on what is left of the line's
gross amount after the volume discount.

### Rounding

The volume discount and the customer discount of a line are each rounded to a whole cent as soon as they are worked out.
Both round to the nearest cent, and an exact half goes to the even cent.

The net amount of a line is its gross amount minus its two rounded discounts.

## Minimum charge

The subtotal of an invoice is the sum of the net amounts of its lines. If it is below `minimum.amount`, the invoice gets a
top-up equal to the difference. The top-up is a net amount in the tax class `minimum.tax_class`, and no discount applies to
it. In all other cases the top-up is 0.

An invoice that has only credit lines gets no top-up.

## Tax

Tax is worked out per invoice and tax class. The taxable amount of a class is the sum of the net amounts of the invoice's
lines in that class, plus the top-up if it belongs to that class. It may be negative, and so may the tax.

The tax of a class is its taxable amount times its rate, rounded once to the nearest cent. An exact half goes away from
zero, for negative amounts as well.

## Output

A list with one object per invoice:

    {"id": str, "top_up": int, "net": int, "taxes": [[tax class, tax], ...], "total": int}

- `net` is the subtotal plus the top-up.
- `taxes` has one pair for each tax class that has at least one line on the invoice, and one for `minimum.tax_class` if the
  top-up is above 0. A class appears once, also when its tax is 0. The pairs are in alphabetical order of the tax class,
  digits before letters.
- `total` is `net` plus all the taxes.

The invoices are grouped by customer, in the order of `customers`. A customer's invoices are listed by `issued`, newest
first, and invoices issued on the same day keep the order they have in the input.

All amounts are integers (`1`, not `1.0`).
