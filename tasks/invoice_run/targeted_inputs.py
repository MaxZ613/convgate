"""Small invoice runs in which volumes lie on tier limits, discounts and taxes come out at exact halves, subtotals lie near the
minimum, and credit lines, repeated products, tax-free classes and invoices of one day are common."""
from datetime import date, timedelta

DISCOUNTS = [0, 0, 500, 1000, 1250, 2500, 2500, 3750, 5000, 5000, 7500, 150, 333, 10000]
RATES = [0, 500, 700, 1900, 2500, 5000, 1250, 550, 3750, 10000]


def generate(rng):
    names = ["b", "a", "10", "9", "ab", "a1"]
    classes = rng.sample(names, rng.choice([2, 3, 3, 4]))
    rates = {name: rng.choice(RATES) for name in classes}
    if rng.random() < 0.5:
        rates[rng.choice(classes)] = 0
    bounds = sorted(rng.sample([1, 2, 3, 4, 5, 8, 10, 12, 20], rng.choice([0, 1, 2, 2, 3])))
    # The discounts differ, so that a wrong tier shows, and need not grow with the volume
    steps = rng.sample([0, 500, 1000, 1250, 2000, 2500, 3750, 5000, 7500, 333], len(bounds) + 1)
    if rng.random() < 0.65:
        steps = [0, *(step or 1500 for step in steps[1:])]
    tiers = [{"up_to": bound, "discount": step} for bound, step in zip([*bounds, None], steps)]

    ids = ["zoe", "m2", "abe", "m10", "kim"]
    customers = [{"id": name, "discount": rng.choice(DISCOUNTS)} for name in rng.sample(ids, rng.choice([2, 3, 4]))]
    first = date(rng.randrange(2000, 2099), rng.choice([1, 2, 12]), 28)
    issued = [(first + timedelta(days=n)).isoformat() for n in rng.sample(range(8), 3)]

    invoices, scale = [], rng.choice([1, 1, 100, 3000])
    for n in range(rng.randrange(4, 9)):
        products = rng.sample(["p", "q", "r1", "s"], rng.choice([1, 2, 3]))
        only_credit = rng.random() < 0.18
        lines = []
        for _ in range(rng.choice([1, 2, 3, 4, 5])):
            quantity = rng.choice([1, 1, 2, 3, 5, rng.randrange(1, 25)])
            if bounds and rng.random() < 0.45:
                quantity = max(1, rng.choice(bounds) + rng.choice([0, 0, 1]))
            if only_credit or rng.random() < 0.22:
                quantity = -quantity
            price = rng.choice([1, 2, 3, 5, 6, 7, 9, 10, 25, 50, 90, 250, rng.randrange(1, 200)]) * rng.choice([1, scale])
            lines.append({"product": rng.choice(products), "quantity": quantity,
                          "unit_price": 0 if rng.random() < 0.06 else price, "tax_class": rng.choice(classes)})
        if not only_credit and rng.random() < 0.3:  # one volume made of two lines that reach a limit only together
            total = max(2, rng.choice(bounds or [6]) + rng.choice([0, 1]))
            part = rng.randrange(1, total)
            for quantity in (part, total - part):
                lines.append({"product": "t", "quantity": quantity, "unit_price": rng.choice([5, 10, 25, 50, 333]),
                              "tax_class": rng.choice(classes)})
        invoices.append({"id": f"{rng.choice('xya')}{9 - n}", "customer": rng.choice(customers)["id"],
                         "issued": rng.choice(issued), "lines": lines})

    # A minimum among the sizes that occur: near the gross amount of an invoice, before or after some discount
    gross = [sum(line["quantity"] * line["unit_price"] for line in invoice["lines"]) for invoice in invoices]
    amount = rng.choice([0, 1, max(gross), rng.choice(gross), rng.choice(gross), rng.choice(gross) * 3 // 4, max(gross) * 2, 60 * scale, 35])
    minimum = {"amount": min(max(amount, 0), 900000), "tax_class": rng.choice(classes)}
    return {"customers": customers, "tiers": tiers, "tax_rates": rates, "minimum": minimum, "invoices": invoices}
