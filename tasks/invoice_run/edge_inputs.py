"""The edge grader's inputs: the edges spec.md names, written from the spec alone before any wrong solution existed.

Edges:
- a product's volume equal to the up_to of its tier, and one above it
- a volume that passes a tier's bound only with several lines of the product together
- a credit line for a product whose volume is on a bound or one above it
- a product that passes a bound only over two invoices together, or only over two products
- one tier only
- a volume discount that ends on half a cent, where the even cent is below, and where it is above
- a customer discount on half a cent, on normal lines and on credit lines
- a line with both discounts
- a discount of 100 %
- a subtotal equal to the minimum, and one cent below it
- an invoice with only credit lines, which gets no top-up
- an invoice with credit and other lines and a subtotal below 0
- a minimum of 0
- a top-up in a tax class with no line on the invoice, and in one that has a line
- a tax that ends on half a cent, above 0 and below 0
- a tax class on the invoice with a rate of 0, or a taxable amount of 0
- a unit price of 0
- tax classes with digits and letters on one invoice
- two invoices of one customer on the same day
- one customer's invoices over a new year
- customers that are not in alphabetical order, and customers without an invoice
- no invoices
- 40 invoices or 12 lines
"""
CLASSES = ["standard", "reduced", "9", "10", "a1", "a"]
DISCOUNTS = [0, 50, 250, 500, 1250, 2500]
DATES = ["2023-12-31", "2024-01-01", "2024-01-01", "2024-02-29", "2024-01-10", "2024-01-09"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    names = rng.sample(["birch", "acme", "10", "9", "b2", "b10"], rng.randint(1, 4))
    customers = [{"id": name, "discount": rng.choice([0, 0, 50, 250, 500, 1250, 10000])} for name in names]
    bounds = sorted(rng.sample([1, 2, 9, 10, 20, 50, 100], rng.choice([0, 1, 2, 2, 3, 5])))
    tiers = [{"up_to": bound, "discount": rng.choice(DISCOUNTS)} for bound in [*bounds, None]]
    if rng.random() < 0.05:
        tiers[-1]["discount"] = 10000
    rates = {name: rng.choice([0, 500, 700, 1900, 1250, 10000]) for name in rng.sample(CLASSES, rng.randint(1, 5))}

    invoices = []
    for n in range(rng.choice([0, 1, 2, 3, 3, 4, 5, 5, 6, 40]) if rng.random() < 0.5 else 4):
        customer = rng.choice(customers)
        lines = _lines(rng, tiers, customer["discount"], list(rates))[:12]
        if len(lines) < 12 and rng.random() < 0.5:
            _add_tax_half(rng, lines, tiers, customer["discount"], rates)
        invoices.append({"id": f"i{n}", "customer": customer["id"], "issued": rng.choice(DATES), "lines": lines})

    amount = rng.choice([0, 0, 1500, 100000])
    if invoices and rng.random() < 0.65:  # on the subtotal of one invoice, or a cent from it
        invoice = rng.choice(invoices)
        discount = next(c["discount"] for c in customers if c["id"] == invoice["customer"])
        amount = sum(_nets(invoice["lines"], tiers, discount)) + rng.choice([0, 0, 1, 1, -1])
        amount = min(max(amount, 0), 1000000)
    minimum = {"amount": amount, "tax_class": rng.choice(list(rates))}
    return {"customers": customers, "tiers": tiers, "tax_rates": rates, "minimum": minimum, "invoices": invoices}


def _lines(rng, tiers, discount, classes):
    kind = rng.random()
    if kind < 0.12:  # credit lines only
        return [_line(rng, "p1", -rng.randint(1, 20), _price(rng, 1, discount), classes) for _ in range(rng.randint(1, 3))]
    lines = []
    if kind < 0.25:  # a credit that is larger than the rest
        lines.append(_line(rng, "p9", -rng.randint(5, 20), rng.randint(5000, 9000), classes))
    if kind > 0.92:  # a long one
        lines += [_line(rng, f"p{rng.randint(1, 4)}", rng.randint(1, 9), rng.randint(1, 500), classes) for _ in range(9)]
    for name in rng.sample(["p1", "p2", "p3"], rng.randint(1, 3)):
        bounds = [tier["up_to"] for tier in tiers[:-1]] or [10]
        volume = max(1, rng.choice(bounds) + rng.choice([0, 0, 1, 1, -1]))
        rate = _volume_discount(tiers, volume)
        parts = [volume]
        if volume > 1 and rng.random() < 0.5:
            first = rng.randint(1, volume - 1)
            parts = [first, volume - first]
        for quantity in parts:
            lines.append(_line(rng, name, quantity, _price(rng, quantity, rng.choice([rate, discount])), classes))
        if rng.random() < 0.3:  # goods of the same product taken back
            lines.append(_line(rng, name, -rng.randint(1, 3), _price(rng, 1, discount), classes))
        if rng.random() < 0.1:
            lines.append(_line(rng, "free", rng.randint(1, 9), 0, classes))
    rng.shuffle(lines)
    return lines


def _line(rng, product, quantity, price, classes):
    return {"product": product, "quantity": quantity, "unit_price": price, "tax_class": rng.choice(classes)}


def _price(rng, quantity, discount):
    """A unit price at which `discount` on `quantity` ends on half a cent, if there is one."""
    halves = [price for price in range(1, 1000) if quantity * price * discount % 10000 == 5000]
    return rng.choice(halves) if halves and rng.random() < 0.7 else rng.randint(1, 3000)


def _volume_discount(tiers, volume):
    return next(tier["discount"] for tier in tiers if tier["up_to"] is None or volume <= tier["up_to"])


def _half_even(amount):
    """`amount` ten-thousandths of a cent as whole cents."""
    cents, rest = divmod(amount, 10000)
    return cents + (rest > 5000 or rest == 5000 and cents % 2)


def _nets(lines, tiers, discount):
    volumes = {}
    for line in lines:
        volumes[line["product"]] = volumes.get(line["product"], 0) + max(0, line["quantity"])
    nets = []
    for line in lines:
        left = line["quantity"] * line["unit_price"]
        if line["quantity"] > 0:
            left -= _half_even(left * _volume_discount(tiers, volumes[line["product"]]))
        nets.append(left - _half_even(left * discount))
    return nets


def _add_tax_half(rng, lines, tiers, discount, rates):
    """Add one line that puts the tax of its class on half a cent, if a price does that."""
    name, quantity = rng.choice(list(rates)), rng.choice([1, -1])
    taxable = sum(net for net, line in zip(_nets(lines, tiers, discount), lines) if line["tax_class"] == name)
    first = rng.randint(1, 3000)
    for price in range(first, first + 400):
        line = {"product": "extra", "quantity": quantity, "unit_price": price, "tax_class": name}
        if (taxable + _nets([line], tiers, discount)[0]) * rates[name] % 10000 == 5000:
            lines.append(line)
            return
