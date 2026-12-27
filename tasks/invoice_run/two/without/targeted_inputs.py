"""Inputs aimed at the rules of the spec: tier bounds, halves, credit lines, the minimum, tax classes and the order."""
from datetime import date, timedelta
from math import gcd

DISCOUNTS = [250, 500, 500, 750, 1000, 1250, 2500, 5000, 725, 333]
RATES = [5000, 5000, 1000, 3000, 7000, 200, 600, 1400, 1800, 1900, 700, 725, 2500]
CLASSES = ["a", "b", "z", "9", "10", "z2", "z10", "standard", "reduced", "0x"]
PRODUCTS = ["pen", "ink", "tea", "p1", "p10", "9"]
CUSTOMERS = ["mia", "bo", "zed", "c2", "c10", "7", "al"]


def _half(rng, rate, most=3000):
    """An amount above 0 whose part at this rate ends in half a cent, if there is one."""
    step = gcd(rate, 10000)
    if 5000 % step:
        return rng.randint(1, most)
    cycle = 10000 // step
    first = 5000 // step * pow(rate // step, -1, cycle) % cycle
    return first + cycle * rng.randint(0, max(0, (most - first) // cycle))


def _half_tax(rng, rate):
    """The same, most often an odd amount whose tax ends in half a cent above an even one."""
    for _ in range(12):
        amount = _half(rng, rate)
        if amount % 2 and amount * rate // 10000 % 2 == 0:
            break
    return amount


def generate(rng):
    large = rng.random() < 0.15
    customers = [{"id": name, "discount": rng.choice(DISCOUNTS)} for name in rng.sample(CUSTOMERS, rng.randint(2, 4))]
    zero = rng.choice(customers)
    zero["discount"] = 0
    if len(customers) == 4 and rng.random() < 0.2:
        next(c for c in customers if c is not zero)["discount"] = 10000

    bounds = sorted(rng.sample([1, 2, 3, 5, 9, 10, 12, 20, 24, 50], rng.choice([0, 1, 2, 2, 3, 3, 4, 5])))
    if large and bounds:
        bounds[-1] = rng.choice([1000, 10000])
    tiers = [{"up_to": bound, "discount": rng.choice(DISCOUNTS)} for bound in [*bounds, None]]
    if rng.random() < 0.6:
        tiers[0]["discount"] = 0
    if rng.random() < 0.1:
        rng.choice(tiers)["discount"] = 10000

    classes = rng.sample(CLASSES, rng.randint(3, 5))
    rates = {name: rng.choice(RATES) for name in classes}
    rates[classes[0]] = 5000
    rates[rng.choice(classes)] = 0
    if rng.random() < 0.15:
        rates[rng.choice(classes)] = 10000
    taxed = [name for name in classes if 0 < rates[name] < 10000] or classes
    base = rng.choice(taxed if rng.random() < 0.8 else classes)
    amount = rng.choice([0, 1, _half(rng, rates[base]), _half(rng, rates[base]), rng.randint(1, 5000), 2000])
    world = _World(rng, customers, zero, tiers, bounds, rates, taxed, amount, base)

    makers = [world.at_bound, world.at_bound, world.same_product, world.halves, world.halves, world.credit_only,
              world.credit_tax, world.charge_tax, world.at_minimum, world.at_minimum, world.topped_up, world.below_zero, world.free]
    rng.shuffle(makers)
    if not large:
        makers = makers[:rng.randint(9, 13)]
    drafts = [make() for make in makers]
    if large:
        drafts += [world.long() for _ in range(3)]
    if rng.random() < 0.02:
        drafts = []

    start = date(rng.choice([2000, 2023, 2024, 2098]), rng.choice([1, 9, 12]), rng.randint(1, 28))
    days = [(start + timedelta(days=rng.choice([0, 1, 5, 30, 300]))).isoformat() for _ in range(3)]
    ids = rng.sample([f"i{n}" for n in range(1, 13)] + ["a", "b", "z", "5", "40"], len(drafts))
    return {
        "customers": customers,
        "tiers": tiers,
        "tax_rates": rates,
        "minimum": {"amount": amount, "tax_class": base},
        "invoices": [{"id": name, "customer": customer["id"], "issued": rng.choice(days), "lines": lines}
                     for name, (customer, lines) in zip(ids, drafts)],
    }


class _World:
    def __init__(self, rng, customers, zero, tiers, bounds, rates, taxed, amount, base):
        self.rng, self.customers, self.zero, self.tiers, self.bounds = rng, customers, zero, tiers, bounds
        self.rates, self.taxed, self.amount, self.base = rates, taxed, amount, base

    def line(self, quantity, price, tax_class=None, product=None):
        return {"product": product or self.rng.choice(PRODUCTS), "quantity": quantity, "unit_price": price,
                "tax_class": tax_class or self.rng.choice(list(self.rates))}

    def price(self):
        return self.rng.choice([self.rng.randint(1, 400), 10 * self.rng.randint(1, 60), 5 * self.rng.randint(1, 99)])

    def volume(self):
        """At a bound or just next to it."""
        return min(10000, max(1, self.rng.choice(self.bounds or [4]) + self.rng.choice([0, 0, 0, 1, -1])))

    def split(self, volume):
        if volume == 1:
            return [1]
        cut = self.rng.randint(1, volume - 1)
        return [cut, volume - cut]

    def at_bound(self):
        """One product, its volume at a bound, sometimes with a credit line of that product."""
        rng, product, volume = self.rng, self.rng.choice(PRODUCTS), self.volume()
        lines = [self.line(volume, self.price() + self.amount // volume, product=product)]
        if rng.random() < 0.5:
            lines.append(self.line(-rng.randint(1, 5), self.price(), product=product))
            rng.shuffle(lines)
        return rng.choice([self.zero, rng.choice(self.customers)]), lines

    def same_product(self):
        """The volume is at a bound only over several lines, of other prices and classes."""
        rng, product = self.rng, self.rng.choice(PRODUCTS)
        lines = [self.line(quantity, self.price(), product=product) for quantity in self.split(self.volume())]
        if rng.random() < 0.3:
            lines.append(dict(lines[0]))
        if rng.random() < 0.6:
            lines.append(self.line(-rng.randint(1, 12), self.price(), product=product))
        if rng.random() < 0.6:
            other = rng.choice([name for name in PRODUCTS if name != product])
            lines.append(self.line(self.volume(), self.price(), product=other))
        rng.shuffle(lines)
        return rng.choice(self.customers), lines

    def halves(self):
        """Single amounts whose discounts end in half a cent."""
        rng, customer = self.rng, self.rng.choice([self.zero, *self.customers])
        lines = []
        for product in rng.sample(PRODUCTS, rng.randint(1, 3)):
            if rng.random() < 0.4:
                lines.append(self.line(-1, _half(rng, customer["discount"] or 500), product=product))
            else:
                quantity, price = self.half_charge(customer)
                lines.append(self.line(quantity, price, product=product))
        return customer, lines

    def half_charge(self, customer):
        """Quantity and price of a line in any tier. Its volume discount, or else the customer's, ends in half a cent."""
        rng, n = self.rng, self.rng.randrange(len(self.tiers))
        low = self.bounds[n - 1] + 1 if n else 1
        high = self.bounds[n] if n < len(self.bounds) else low + 9
        rate = self.tiers[n]["discount"] or customer["discount"] or 500
        for _ in range(40):
            quantity, price = min(10000, rng.randint(low, high)), rng.randint(1, 400)
            if quantity * price * rate % 10000 == 5000:
                break
        return quantity, price

    def credit_only(self):
        rng, customer = self.rng, self.rng.choice(self.customers)
        lines = [self.line(-1, _half(rng, customer["discount"] or 500)) if rng.random() < 0.5
                 else self.line(-self.volume(), self.price()) for _ in range(rng.randint(1, 3))]
        return customer, lines

    def credit_tax(self):
        """A negative taxable amount whose tax ends in half a cent, over one or more lines."""
        rng, name = self.rng, self.rng.choice(self.taxed)
        amount = _half_tax(rng, self.rates[name])
        amounts = self.split(amount) if rng.random() < 0.6 else [amount]
        return self.zero, [self.line(-1, amount, name) for amount in amounts]

    def charge_tax(self):
        """The same above the minimum, made with a credit line after exact discounts."""
        rng, name = self.rng, self.rng.choice(self.taxed)
        return self.zero, self.exactly(self.above_minimum(self.rates[name]), name, name)

    def above_minimum(self, rate):
        for _ in range(12):
            amount = _half_tax(self.rng, rate)
            if amount >= self.amount:
                return amount
        return self.amount + amount

    def exactly(self, wanted, one, two):
        """Lines of a customer without a discount that come to this subtotal."""
        rng = self.rng
        if self.tiers[0]["discount"] == 0 and wanted and rng.random() < 0.6:
            return [self.line(1, wanted, one)]
        rate = self.tiers[0]["discount"]
        if rate == 10000:
            return [self.line(1, wanted, one)]
        thousands = wanted // (10000 - rate) + 1
        product, other = rng.sample(PRODUCTS, 2)
        left = thousands * (10000 - rate)
        lines = [self.line(1, min(1000000, thousands * 10000), one, product), self.line(-1, left - wanted, two, other)]
        rng.shuffle(lines)
        return lines

    def at_minimum(self):
        wanted = max(0, self.amount + self.rng.choice([0, 0, 0, 0, -1, 1]))
        others = [name for name in self.rates if name != self.base]
        return self.zero, self.exactly(wanted, self.rng.choice(others), self.rng.choice(others))

    def topped_up(self):
        """Below the minimum, with lines in its class only, or in none of it."""
        rng = self.rng
        names = rng.choice([[self.base], [name for name in self.rates if name != self.base]])
        most = max(1, self.amount // 3)
        return rng.choice(self.customers), [
            self.line(1, rng.randint(0, most), rng.choice(names)) for _ in range(rng.randint(1, 3))]

    def below_zero(self):
        """More credit than charge."""
        rng = self.rng
        lines = [self.line(rng.randint(1, 3), self.price()), self.line(-rng.randint(4, 9), 100 + self.price())]
        rng.shuffle(lines)
        return rng.choice(self.customers), lines

    def free(self):
        """Lines that come to nothing: a price of 0, or a class whose credit takes back its charge."""
        rng = self.rng
        if rng.random() < 0.3:
            return rng.choice(self.customers), [self.line(-rng.randint(1, 5), self.price()), self.line(1, 0)]
        if rng.random() < 0.5:
            return rng.choice(self.customers), [self.line(rng.choice([1, 2, -1]), 0)]
        name, price = rng.choice(self.taxed), self.price()
        return self.zero, [self.line(1, price, name), self.line(-1, price, name), self.line(2, self.price())]

    def long(self):
        rng = self.rng
        top = rng.choice([100, 10000])
        lines = [self.line(rng.choice([1, 1, 1, -1]) * rng.randint(1, top), rng.randint(0, 1000000))
                 for _ in range(rng.randint(6, 12))]
        return rng.choice(self.customers), lines
