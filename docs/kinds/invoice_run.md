# Kinds of mistake: `invoice_run`

From `tasks/invoice_run/spec.md` alone, in the order of the spec.

| Kind | Rule it breaks | What the solution does |
|---|---|---|
| tier edge | Volume discount: a tier goes up to and including its `up_to` | It puts a volume equal to `up_to` in the next tier. |
| product volume | Volume discount: volume is summed per product and invoice | It uses the quantity of each line alone, or splits it by price or tax class, or sums over several invoices. |
| credit in volume | Volume discount: credit lines are left out of the volume | It takes the quantity of credit lines off the volume. |
| credit volume discount | Volume discount: credit lines get none | It gives a credit line the volume discount of its product. |
| whole line | Volume discount: the tier's discount applies to the whole gross amount | It discounts only the part of the volume that lies in each tier. |
| credit customer discount | Customer discount: it applies to credit lines too | It gives credit lines no customer discount. |
| discount base | Customer discount: worked out on what the volume discount leaves | It works it out on the gross amount, or adds the two rates up. |
| discount rounding | Rounding: each discount is rounded at once, a half to the even cent | It rounds halves up, or rounds only after both discounts. |
| minimum base | Minimum charge: the subtotal of net amounts is compared | It compares the amount before discounts or after tax. |
| credit-only invoice | Minimum charge: an invoice with only credit lines gets no top-up | It tops such an invoice up to the minimum. |
| top-up use | Tax and Output: the top-up is part of `net` and is taxed in `minimum.tax_class` | It leaves the top-up out of `net` or out of the tax, or taxes it in another class. |
| tax rounding | Tax: rounded once per class, a half away from zero | It rounds the tax of each line, or sends halves to the even cent or always up. |
| classes listed | Output: a pair for each class with a line or a top-up, in alphabetical order | It leaves out classes whose tax is 0, lists classes that aren't used, or keeps the order of the lines. |
| invoice order | Output: by customer as in `customers`, then newest first, then input order | It lists the oldest first, sorts customers by id, or turns round invoices of the same day. |
