"""Targeted inputs: a few dense invoices around tier bounds, exact halves, credit lines and the minimum charge."""
DATES = ("2023-12-31", "2024-01-01", "2024-02-29", "2024-03-01", "2024-10-02", "2024-09-30", "2000-01-01", "2099-12-31")
NAMES = ("std", "red", "zero", "a", "b", "a1", "9", "10", "1b", "z0", "0", "aa")
DISCOUNTS = (500, 1250, 2500, 5000, 750, 250, 1500, 300, 3333)
RATES = (5000, 2500, 1250, 500, 1900, 700, 750, 7500, 1950)


def generate(rng):
    """One input. `rng` is a random.Random."""
    if rng.random() < 0.06:
        return _large(rng)
    names = rng.sample(["zed", "b2", "b10", "mia", "acme", "7up", "k"], rng.randint(3, 5))
    customers = [{"id": name, "discount": rng.choice(DISCOUNTS)} for name in names]
    customers[rng.randrange(len(customers))]["discount"] = 0
    if rng.random() < 0.1:
        rng.choice([c for c in customers if c["discount"]])["discount"] = rng.choice([1, 9999, 10000])

    bounds = sorted(rng.sample(range(4, 40), rng.choice([1, 2, 2, 3])))
    shares = rng.sample(DISCOUNTS, len(bounds) + 1)
    if rng.random() < 0.6:
        shares.sort()
    if rng.random() < 0.4:
        shares[0] = 0
    tiers = [{"up_to": up_to, "discount": share} for up_to, share in zip([*bounds, None], shares)]

    classes = rng.sample(NAMES, rng.choice([2, 3, 3]))
    rates = {name: rng.choice(RATES) for name in classes}
    if rng.random() < 0.3:
        rates[rng.choice(classes)] = rng.choice([0, 0, 10000])
    amount = rng.choice([0, rng.randint(1, 500), rng.randint(500, 3000), rng.randint(500, 3000), rng.randint(3000, 20000)])
    maker = _Maker(rng, tiers, classes, [v for b in rng.sample(bounds, min(2, len(bounds))) for v in (b, b + 1)])

    kinds = ["spread", "spread", "spread", "credit", "credit", "small", "negative", rng.choice(["free", "small", "credit"])]
    zero = next(c for c in customers if c["discount"] == 0)
    others = [c for c in customers if c["discount"]] or customers
    owners = [zero, rng.choice(others), rng.choice([zero, *others]), zero, *(rng.choice(others[:3]) for _ in range(4))]
    dates = rng.sample(DATES, 3)
    invoices = [
        {"customer": owner["id"], "issued": rng.choice(dates), "lines": getattr(maker, kind)(owner["discount"])}
        for kind, owner in zip(kinds, owners)
    ]
    rng.shuffle(invoices)
    numbers = rng.sample(range(1, 30), len(invoices))
    return {
        "customers": customers,
        "tiers": tiers,
        "tax_rates": rates,
        "minimum": {"amount": amount, "tax_class": rng.choice(classes)},
        "invoices": [{"id": f"i{number}", **invoice} for number, invoice in zip(numbers, invoices)],
    }


class _Maker:
    def __init__(self, rng, tiers, classes, volumes):
        self.rng, self.tiers, self.classes, self.volumes = rng, tiers, classes, volumes

    def line(self, product, quantity, volume, discount, high=900, tax_class=None):
        """A line whose price is picked, if a few tries find one, so that a discount ends in an exact half."""
        rng, share = self.rng, 0
        if quantity > 0:
            share = next(t["discount"] for t in self.tiers if t["up_to"] is None or t["up_to"] >= volume)
        wanted = rng.choice(["volume", "customer", "any"])
        for _ in range(40):
            price = rng.randint(1, high)
            first, half = divmod(quantity * price * share, 10000)
            if wanted == "any" or wanted == "volume" and half == 5000:
                break
            left = quantity * price - first - (half > 5000)
            if wanted == "customer" and half != 5000 and left * discount % 10000 == 5000:
                break
        return {"product": product, "quantity": quantity, "unit_price": price,
                "tax_class": tax_class or rng.choice(self.classes)}

    def spread(self, discount):
        """One product on two or three lines, a credit line for it, and a second product."""
        rng = self.rng
        volume, product, other = rng.choice(self.volumes), *rng.sample(["p", "q", "r2"], 2)
        cuts = sorted(rng.sample(range(1, volume), min(volume - 1, rng.choice([1, 1, 2]))))
        parts = [high - low for low, high in zip([0, *cuts], [*cuts, volume])]
        lines = [self.line(product, part, volume, discount) for part in parts]
        if rng.random() < 0.7:
            lines.append(self.line(product, -rng.randint(1, volume), 0, discount, 300))
        if rng.random() < 0.6:
            volume = rng.choice(self.volumes)
            lines.append(self.line(other, volume, volume, discount))
        rng.shuffle(lines)
        return lines

    def credit(self, discount):
        rng = self.rng
        same = rng.choice(self.classes)
        return [self.line(rng.choice("pq"), -rng.randint(1, 12), 0, discount, 400, rng.choice([same, None]))
                for _ in range(rng.randint(1, 3))]

    def small(self, discount):
        """Little money, so often below the minimum."""
        rng = self.rng
        same, volume = rng.choice(self.classes), rng.choice(self.volumes)
        lines = [self.line("p", volume, volume, discount, 30, same)]
        if rng.random() < 0.5:
            lines.append(self.line("q", -rng.randint(1, 5), 0, discount, 30, rng.choice([same, None])))
        return lines

    def negative(self, discount):
        """More taken back than sold."""
        volume = self.rng.choice(self.volumes)
        return [self.line("p", -volume - self.rng.randint(1, 20), 0, discount, 900),
                self.line("p", volume, volume, discount, 20)]

    def free(self, discount):
        """The only line that is not a credit line costs nothing."""
        volume = self.rng.choice(self.volumes)
        return [{**self.line("q", volume, volume, discount), "unit_price": 0}, *self.credit(discount)[:2]]


def _large(rng):
    customers = [{"id": f"c{n}", "discount": rng.choice([0, rng.randint(0, 10000), rng.choice(DISCOUNTS)])}
                 for n in rng.sample(range(1, 40), rng.randint(5, 20))]
    bounds = sorted(rng.sample(range(1, 10001), rng.randint(2, 5)))
    rates = {name: rng.randint(0, 10000) for name in rng.sample(NAMES, rng.randint(3, 6))}
    invoices = []
    for n in rng.sample(range(100), rng.randint(12, 40)):
        lines = []
        for _ in range(rng.randint(1, 12)):
            quantity = min(10000, max(1, rng.choice([rng.choice(bounds) + rng.randint(0, 1), rng.randint(1, 10000)])))
            lines.append({"product": f"p{rng.randint(1, 6)}", "quantity": quantity * rng.choice([1, 1, 1, -1]),
                          "unit_price": rng.choice([rng.randint(0, 1000000), rng.randint(0, 999)]),
                          "tax_class": rng.choice(list(rates))})
        invoices.append({"id": f"i{n}", "customer": rng.choice(customers)["id"], "issued": rng.choice(DATES), "lines": lines})
    return {
        "customers": customers,
        "tiers": [{"up_to": up_to, "discount": rng.randint(0, 10000)} for up_to in [*bounds, None]],
        "tax_rates": rates,
        "minimum": {"amount": rng.randint(0, 1000000), "tax_class": rng.choice(list(rates))},
        "invoices": invoices,
    }
