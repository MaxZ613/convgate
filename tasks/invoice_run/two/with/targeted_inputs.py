"""Inputs that sit on the edges of the rules in spec.md. Every choice is made through `rng`."""

HALVES = [5000, 2500, 7500, 1250, 500, 1500, 4500, 350, 750]
OTHERS = [0, 333, 700, 1000, 1900, 2000]
CLASS_NAMES = ["10", "9", "a", "a10", "a9", "b", "z", "std", "red", "0x", "mid"]
CUSTOMER_NAMES = ["zeta", "acme", "mill", "10", "9", "birch", "c2", "c10"]
DATES = ["2023-12-31", "2024-01-01", "2024-01-30", "2024-02-01", "2024-02-29", "2023-02-28", "2099-12-31", "2000-01-01",
         "2024-11-02", "2024-02-11", "2023-10-09", "2023-09-10"]


def generate(rng):
    """One input: a few customers, a tier table with low bounds, and one invoice of most kinds."""
    names = rng.sample(CUSTOMER_NAMES, rng.randint(3, 5))
    discounts = [0, rng.choice([5000, 2500, 7500]), rng.choice(HALVES + OTHERS), rng.choice(OTHERS), rng.choice([10000, 0, 100])]
    customers = [{"id": name, "discount": discount} for name, discount in zip(names, discounts)]
    rng.shuffle(customers)

    bounds = sorted(rng.sample(range(2, 40), rng.randint(1, 4)))
    steps = rng.sample(HALVES, len(bounds)) + [rng.choice([0, 0, 1000, 300, 3000])]
    if rng.random() < 0.5:
        steps.sort()
    else:
        rng.shuffle(steps)
    tiers = [{"up_to": up_to, "discount": step} for up_to, step in zip([*bounds, None], steps)]

    classes = rng.sample(CLASS_NAMES, rng.randint(3, 5))
    rates = [rng.choice([5000, 2500]), 0, rng.choice(HALVES), rng.choice(HALVES + OTHERS), rng.choice([1900, 10000, 700])]
    tax_rates = dict(zip(classes, rates))
    classes = list(tax_rates)
    rng.shuffle(classes)
    tax_rates = {name: tax_rates[name] for name in classes}
    minimum = {"amount": rng.choice([0, 1, 1000, rng.randint(200, 3000), rng.randint(3000, 30000)]),
               "tax_class": rng.choice(classes)}

    makers = [_edge, _edge, _with_credit, _credit_only, _credit_only, _one_line, _one_line, _one_line, _more_back, _near_minimum,
              _same_class]
    makers = rng.sample(makers, rng.randint(7, len(makers)))
    makers += [maker for maker, chance in ((_free, 0.3), (_large, 0.15), (_long, 0.1)) if rng.random() < chance]
    rng.shuffle(makers)
    dates = rng.sample(DATES, 3)
    buyers = [customer["id"] for customer in customers]
    numbers = rng.sample(range(1, 30), len(makers))
    invoices = [{"id": f"i{number}", "customer": rng.choice(buyers), "issued": rng.choice(dates),
                 "lines": maker(rng, bounds, classes, minimum)} for number, maker in zip(numbers, makers)]
    first, second = rng.sample(invoices, 2)
    second["customer"], second["issued"] = first["customer"], first["issued"]

    own = {customer["id"]: customer["discount"] for customer in customers}
    for invoice in invoices:
        if len(invoice["lines"]) == 1:
            _aim_at_half(rng, invoice["lines"][0], own[invoice["customer"]], tiers)
    return {"customers": customers, "tiers": tiers, "tax_rates": tax_rates, "minimum": minimum, "invoices": invoices}


def _line(product, quantity, price, tax_class):
    return {"product": product, "quantity": quantity, "unit_price": price, "tax_class": tax_class}


def _price(rng):
    return rng.choice([rng.randint(1, 60), rng.randint(50, 999), rng.randint(500, 5000)])


def _product(rng):
    return f"p{rng.randint(1, 3)}"


def _parts(rng, total, most):
    """`total` as a sum of up to `most` positive numbers."""
    cuts = sorted(rng.sample(range(1, total), min(total - 1, rng.randint(1, most) - 1)))
    return [high - low for low, high in zip([0, *cuts], [*cuts, total])]


def _edge(rng, bounds, classes, minimum):
    """A product on several lines whose volume is a bound, or one more."""
    product, volume = _product(rng), rng.choice(bounds) + rng.choice([0, 0, 1])
    lines = [_line(product, part, _price(rng), rng.choice(classes)) for part in _parts(rng, volume, 3)]
    if rng.random() < 0.4:
        lines.append(_line("p4", rng.choice(bounds), _price(rng), rng.choice(classes)))
    if rng.random() < 0.2:
        lines.append(dict(lines[0]))
    rng.shuffle(lines)
    return lines


def _with_credit(rng, bounds, classes, minimum):
    """Goods sold just above a bound, and some of the same product taken back."""
    product, bound = _product(rng), rng.choice(bounds)
    lines = [_line(product, part, rng.randint(200, 5000), rng.choice(classes)) for part in _parts(rng, bound + 1, 2)]
    lines.append(_line(product, -rng.randint(1, bound), _price(rng), rng.choice(classes)))
    rng.shuffle(lines)
    return lines


def _credit_only(rng, bounds, classes, minimum):
    return [_line(_product(rng), -rng.randint(1, bounds[-1] + 3), _price(rng), rng.choice(classes))
            for _ in range(rng.choice([1, 1, 2, 3]))]


def _one_line(rng, bounds, classes, minimum):
    quantity = rng.choice([1, rng.choice(bounds), rng.choice(bounds) + 1])
    return [_line(_product(rng), quantity, _price(rng), rng.choice(classes))]


def _more_back(rng, bounds, classes, minimum):
    """More taken back than sold."""
    lines = [_line(_product(rng), rng.randint(1, 5), rng.randint(1, 200), rng.choice(classes)),
             _line(_product(rng), -rng.randint(5, 30), rng.randint(201, 3000), rng.choice(classes))]
    rng.shuffle(lines)
    return lines


def _near_minimum(rng, bounds, classes, minimum):
    """A gross amount at the minimum or a little above it."""
    amount = min(1000000, minimum["amount"] + rng.choice([0, rng.randint(0, minimum["amount"] // 5 + 1)]))
    return [_line(_product(rng), 1, amount, rng.choice(classes))]


def _same_class(rng, bounds, classes, minimum):
    """Several small lines of one tax class."""
    tax_class, sign = rng.choice(classes), rng.choice([1, 1, -1])
    return [_line(f"p{n}", sign * rng.randint(1, 3), rng.randint(1, 99), tax_class) for n in range(rng.randint(2, 5))]


def _free(rng, bounds, classes, minimum):
    lines = [_line(_product(rng), rng.choice([1, rng.choice(bounds)]), 0, rng.choice(classes))]
    if rng.random() < 0.5:
        lines.append(_line(_product(rng), -rng.randint(1, 9), _price(rng), rng.choice(classes)))
    return lines


def _large(rng, bounds, classes, minimum):
    return [_line(_product(rng), rng.choice([1, 1, -1]) * rng.randint(9000, 10000), rng.randint(900000, 1000000), rng.choice(classes))
            for _ in range(rng.randint(1, 2))]


def _long(rng, bounds, classes, minimum):
    return [_line(f"p{rng.randint(1, 5)}", rng.choice([1, 1, 1, -1]) * rng.randint(1, 12), _price(rng), rng.choice(classes))
            for _ in range(12)]


def _aim_at_half(rng, line, own, tiers):
    """Looks for a price near the line's own that makes one of its discounts an exact half."""
    if line["unit_price"] == 0 or rng.random() < 0.2:
        return
    rates = [own] if line["quantity"] < 0 else [own, *(tier["discount"] for tier in tiers)]
    rates = [rate for rate in rates if rate % 10000]
    if not rates:
        return
    rate = rng.choice(rates)
    for price in range(line["unit_price"], min(line["unit_price"] + 80, 1000000)):
        if line["quantity"] * price * rate % 10000 == 5000:
            line["unit_price"] = price
            return
