"""generate(rng): one allowed input."""
from datetime import date, timedelta

NAMES = ["10", "2", "9z", "a", "a1", "b", "food", "reduced", "standard", "zero", "z9", "0x"]
RATES = [0, 5000, 5000, 2500, 500, 700, 1900, 1250, 10000]
DISCOUNTS = [500, 1000, 250, 1250, 300, 2500, 5000, 750, 50]
DAYS = [date(2023, 12, 31), date(2024, 1, 2), date(2024, 2, 29), date(2024, 10, 9), date(2025, 1, 1)]


def generate(rng):
    customers = _customers(rng)
    tiers = _tiers(rng)
    names = rng.sample(NAMES, rng.randint(2, 5))
    rates = {name: rng.choice(RATES) if rng.random() < 0.8 else rng.randint(1, 9999) for name in names}
    if rng.random() < 0.7:
        rates[names[0]] = 0
    if not rates[names[-1]]:
        rates[names[-1]] = rng.choice(RATES[1:])
    amount = rng.choice([0, 1, 1000, 1500, 2050, 2510, rng.randint(1, 5000), rng.randint(1, 5000), rng.randint(5000, 90000)])
    setting = customers, tiers, rates, amount

    size = rng.random()
    if size < 0.02:
        count = 0
    elif size < 0.93:
        count = rng.randint(6, 9)
    else:
        count = rng.randint(10, 20)
    kinds = [_edge, _credits, _cheap, _halves, _mixed, _near_minimum]
    kinds = (kinds + [rng.choice([*kinds, _edge, _plain, _large, _free]) for _ in range(20)])[:count]
    rng.shuffle(kinds)
    busy = rng.sample(customers, min(len(customers), rng.randint(2, 3)))
    days = rng.sample(DAYS, rng.randint(2, 3))
    if rng.random() < 0.5:
        days.append(days[0] + timedelta(days=1))
    invoices = []
    for number, kind in zip(rng.sample(range(1, 120), count), kinds):
        customer = rng.choice(busy)
        lines = kind(rng, setting, customer["discount"])
        rng.shuffle(lines)
        invoices.append({"id": f"i{number}", "customer": customer["id"], "issued": rng.choice(days).isoformat(), "lines": lines[:12]})
    return {
        "customers": customers,
        "tiers": tiers,
        "tax_rates": rates,
        "minimum": {"amount": amount, "tax_class": rng.choice(names)},
        "invoices": invoices,
    }


def _customers(rng):
    ids = rng.sample(["c9", "c10", "b", "7up", "acme", "zeta", "c1"], rng.randint(2, 5))
    discounts = [0, rng.choice(DISCOUNTS), rng.choice(DISCOUNTS), rng.randint(1, 9999), rng.choice([10000, 3333, 1500])]
    first = discounts[:len(ids)]
    rng.shuffle(first)
    return [{"id": name, "discount": discount} for name, discount in zip(ids, first)]


def _tiers(rng):
    count = rng.choice([0, 1, 2, 2, 3, 3, 4, 5])
    top = rng.choice([12, 40, 40, 100, 10000])
    bounds = sorted(rng.sample(range(1, top + 1), count))
    if count > 1 and rng.random() < 0.3:
        bounds[1] = bounds[0] + 1
        bounds = sorted(set(bounds))
    discounts = rng.sample([250, 500, 750, 1000, 1250, 1500, 2500, 5000, rng.randint(1, 9999)], len(bounds) + 1)
    if rng.random() < 0.7:
        discounts.sort()
    if rng.random() < 0.65:
        discounts[0] = 0
    return [{"up_to": bound, "discount": discount} for bound, discount in zip([*bounds, None], discounts)]


def _line(product, quantity, price, tax_class):
    return {"product": product, "quantity": quantity, "unit_price": price, "tax_class": tax_class}


def _product(rng):
    return f"p{rng.randint(1, 5)}"


def _class(rng, setting):
    return rng.choice(list(setting[2]))


def _discount_at(tiers, volume):
    return [tier["discount"] for tier in tiers if tier["up_to"] is None or volume <= tier["up_to"]][0]


def _volume(rng, tiers):
    bounds = [tier["up_to"] for tier in tiers[:-1]]
    if not bounds:
        return rng.randint(1, 30)
    return min(10000, rng.choice(bounds) + rng.choice([0, 0, 0, 1, 1, rng.randint(1, 20)]))


def _parts(rng, volume):
    count = min(volume, rng.choice([1, 2, 2, 3]))
    cuts = sorted(rng.sample(range(1, volume), count - 1)) if count > 1 else []
    return [high - low for low, high in zip([0, *cuts], [*cuts, volume])]


def _edge(rng, setting, own):
    lines = []
    for product in rng.sample(["p1", "p2", "p3", "p4", "p5"], rng.choice([1, 1, 2])):
        volume = _volume(rng, setting[1])
        price, tax_class = rng.randint(100, 9999), _class(rng, setting)
        for part in _parts(rng, volume):
            if rng.random() < 0.4:
                price, tax_class = rng.randint(100, 9999), _class(rng, setting)
            lines.append(_line(product, part, price, tax_class))
        if rng.random() < 0.4:
            lines.append(_line(product, -rng.randint(1, min(volume, 9)), rng.randint(1, price), _class(rng, setting)))
    return lines


def _credits(rng, setting, own):
    """Credit lines only."""
    if rng.random() < 0.75:
        tax_class = _class(rng, setting)
        rate = setting[2][tax_class]
        if rng.random() < 0.3:
            price = _price(rng, lambda p: _is_half(p, own))
        else:
            price = _price(rng, lambda p: p * own % 10000 == 0 and _is_half(p - p * own // 10000, rate))
        return [_line(_product(rng), -1, price, tax_class)]
    return [_line(_product(rng), -rng.randint(1, 40), rng.randint(1, 3000), _class(rng, setting)) for _ in range(rng.randint(1, 3))]


def _cheap(rng, setting, own):
    most = max(2, setting[3] // 3)
    return [_line(f"p{n}", 1, rng.randint(1, most), _class(rng, setting)) for n in range(1, rng.randint(1, 2) + 1)]


def _is_half(amount, points):
    return amount * points % 10000 == 5000


def _price(rng, wanted):
    price = 1
    for _ in range(150):
        price = rng.randint(1, 1500)
        if wanted(price):
            break
    return price


def _halves(rng, setting, own):
    """Lines whose discounts are exact halves where the rates allow it."""
    lines = []
    for n in rng.sample(range(1, 6), rng.randint(1, 3)):
        quantity = rng.choice([1, 1, 2, 3, _volume(rng, setting[1])])
        points = _discount_at(setting[1], quantity)

        def wanted(price):
            gross = quantity * price
            return _is_half(gross, points) or gross * points % 10000 == 0 and _is_half(gross - gross * points // 10000, own)

        lines.append(_line(f"p{n}", quantity, _price(rng, wanted), _class(rng, setting)))
    if rng.random() < 0.5:
        lines.append(_line(_product(rng), -1, _price(rng, lambda p: _is_half(p, own)), _class(rng, setting)))
    return lines


def _mixed(rng, setting, own):
    """Goods and larger credits."""
    product = _product(rng)
    lines = [_line(product, rng.randint(1, 20), rng.randint(0, 500), _class(rng, setting))]
    for _ in range(rng.randint(1, 2)):
        lines.append(_line(rng.choice([product, _product(rng)]), -rng.randint(1, 30), rng.randint(100, 900), _class(rng, setting)))
    return lines


def _near_minimum(rng, setting, own):
    """A gross amount a little above the minimum."""
    gross = setting[3] + rng.choice([0, 1, setting[3] // 50, setting[3] // 10])
    return [_line(_product(rng), 1, gross, _class(rng, setting))]


def _plain(rng, setting, own):
    lines = []
    for _ in range(rng.randint(3, 9)):
        quantity = rng.randint(1, 40)
        lines.append(_line(_product(rng), -quantity if rng.random() < 0.2 else quantity, rng.randint(0, 5000), _class(rng, setting)))
    return lines


def _large(rng, setting, own):
    return [_line(f"p{n}", rng.randint(1000, 10000), rng.choice([7, 13, 999, rng.randint(1, 1000000)]), _class(rng, setting))
            for n in range(1, rng.randint(1, 2) + 1)]


def _free(rng, setting, own):
    """A free product, sometimes next to a credit."""
    lines = [_line(_product(rng), rng.randint(1, 5), 0, _class(rng, setting))]
    if rng.random() < 0.6:
        lines.append(_line(_product(rng), -rng.randint(1, 5), rng.randint(1, 900), _class(rng, setting)))
    return lines
