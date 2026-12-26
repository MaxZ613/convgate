"""check, changes and compare for invoice_run. The kinds are 1 (facts), 2 (totals) and 3 (known changes)."""
import copy
from collections import Counter
from math import gcd

KEYS = {"id", "top_up", "net", "taxes", "total"}


def _is_int(value):
    return type(value) is int


def check(data, output):
    # Kind 1. "A list with one object per invoice", "All amounts are integers", taxes are [tax class, tax] pairs.
    if type(output) is not list or len(output) != len(data["invoices"]):
        return "not a list with one object per invoice"
    for got in output:
        if type(got) is not dict or set(got) != KEYS:
            return "an object without exactly the keys id, top_up, net, taxes and total"
        if not all(_is_int(got[key]) for key in ("top_up", "net", "total")):
            return "an amount is not an integer"
        if type(got["taxes"]) is not list:
            return "taxes is not a list"
        for pair in got["taxes"]:
            if type(pair) is not list or len(pair) != 2 or type(pair[0]) is not str or not _is_int(pair[1]):
                return "taxes holds something else than [tax class, tax]"

    # Kind 1. "One object per invoice": each id of the input occurs once.
    if any(type(got["id"]) is not str for got in output):
        return "an id is not a string"
    if sorted(got["id"] for got in output) != sorted(invoice["id"] for invoice in data["invoices"]):
        return "the ids are not those of the invoices"

    invoices = {invoice["id"]: invoice for invoice in data["invoices"]}
    return _order(data, output, invoices) or next(filter(None, (_one(data, invoices[got["id"]], got) for got in output)), None)


def _order(data, output, invoices):
    place = {customer["id"]: n for n, customer in enumerate(data["customers"])}
    position = {invoice["id"]: n for n, invoice in enumerate(data["invoices"])}
    for got, following in zip(output, output[1:]):
        one, two = invoices[got["id"]], invoices[following["id"]]
        # Kind 1. "grouped by customer, in the order of customers".
        if place[one["customer"]] > place[two["customer"]]:
            return "the customers are out of order"
        if one["customer"] == two["customer"]:
            # Kind 1. "listed by issued, newest first".
            if one["issued"] < two["issued"]:
                return "an older invoice comes before a newer one of the same customer"
            # Kind 1. "invoices issued on the same day keep the order they have in the input".
            if one["issued"] == two["issued"] and position[one["id"]] > position[two["id"]]:
                return "invoices of the same day are not in input order"
    return None


def _one(data, invoice, got):
    lines, minimum = invoice["lines"], data["minimum"]
    name, top_up, net = got["id"], got["top_up"], got["net"]
    classes = [pair[0] for pair in got["taxes"]]
    on_lines = {line["tax_class"] for line in lines}

    # Kind 1. "The pairs are in alphabetical order of the tax class", "A class appears once".
    if any(one >= two for one, two in zip(classes, classes[1:])):
        return f"{name}: the tax classes are not in order, or one is repeated"
    # Kind 1. "one pair for each tax class that has at least one line on the invoice", "also when its tax is 0".
    if not on_lines <= set(classes):
        return f"{name}: a tax class with a line is missing"
    # Kind 1. "and one for minimum.tax_class if the top-up is above 0".
    if top_up > 0 and minimum["tax_class"] not in classes:
        return f"{name}: the tax class of the top-up is missing"
    # Kind 1. The same rule: no other class has a pair.
    if not set(classes) <= on_lines | ({minimum["tax_class"]} if top_up > 0 else set()):
        return f"{name}: a tax class that is not on the invoice"
    # Kind 1. "If it is below minimum.amount, the invoice gets a top-up"; "In all other cases the top-up is 0".
    if top_up < 0:
        return f"{name}: a negative top-up"
    # Kind 1. A top-up fills the subtotal up to minimum.amount, except on "An invoice that has only credit lines".
    if _has_goods(invoice) and net < minimum["amount"]:
        return f"{name}: net is below the minimum"
    # Kind 1. "The net amount of a line is its gross amount minus its two rounded discounts", each from 0 to 100 %.
    gross = [line["quantity"] * line["unit_price"] for line in lines]
    if not sum(g for g in gross if g < 0) <= net - top_up <= sum(g for g in gross if g > 0):
        return f"{name}: the subtotal is outside the gross amounts"
    # Kind 2. "total is net plus all the taxes".
    if got["total"] != net + sum(tax for _, tax in got["taxes"]):
        return f"{name}: total is not net plus the taxes"
    return None


def _has_goods(invoice):
    return any(line["quantity"] > 0 for line in invoice["lines"])


def changes(data, rng):
    makers = [_change_lines, _change_lines, _change_tiers, _change_minimum, _change_rates, _change_customers]
    rng.shuffle(makers)
    made = []
    for maker in makers[:4]:
        changed = copy.deepcopy(data)
        name = maker(changed, rng)
        if name:
            made.append((name, changed))
    return made


def compare(name, data, output, changed, changed_output):
    before, after = ({got["id"]: got for got in out} for out in (output, changed_output))
    kind, _, detail = name.partition(": ")
    edits = dict(part.split("=") for part in detail.split(" ")) if kind == "lines" else {}
    new = {invoice["id"]: invoice for invoice in changed["invoices"]}
    for invoice in data["invoices"]:
        key = invoice["id"]
        old, now = before[key], after[key]
        if kind == "lines":
            reason = _compare_lines(edits.get(key), data, invoice, old, new[key], now)
        else:
            reason = COMPARE[kind](data, invoice, old, changed, now)
        if reason:
            return f"{key}, {name}: {reason}"
    return None


def _same(old, now):
    return None if old == now else "the amounts of this invoice must stay as they are"


def _subtotal(got):
    return got["net"] - got["top_up"]


# --- lines: per invoice, lines are added; the order of lines, customers and tax rates changes too ---


def _change_lines(data, rng):
    names = []
    own = {customer["id"]: customer["discount"] for customer in data["customers"]}
    for invoice in data["invoices"]:
        options = [_double, _refund, _refund, _cancel, _cancel, _halves, _halves, _free]
        rng.shuffle(options)
        for option in options:
            added = option(data, invoice, own[invoice["customer"]], rng)
            if added and len(invoice["lines"]) + len(added) <= 12:
                invoice["lines"] += added
                names.append(f"{invoice['id']}={option.__name__[1:]}")
                break
        rng.shuffle(invoice["lines"])
    rng.shuffle(data["customers"])
    rates = list(data["tax_rates"].items())
    rng.shuffle(rates)
    data["tax_rates"] = dict(rates)
    return "lines: " + " ".join(names) if names else None


def _new_products(invoice, count):
    used, n, found = {line["product"] for line in invoice["lines"]}, 0, []
    while len(found) < count:
        n += 1
        if f"n{n}" not in used:
            found.append(f"n{n}")
    return found


def _line(product, quantity, price, tax_class):
    return {"product": product, "quantity": quantity, "unit_price": price, "tax_class": tax_class}


def _some_class(invoice, rng):
    return rng.choice(invoice["lines"])["tax_class"]


def _whole_price(points, rng):
    """A price of which `points` basis points are a whole number of cents."""
    step = 10000 // gcd(points, 10000)
    return step * rng.randint(1, max(1, 3000 // step))


def _half_prices(points, rng):
    """Two prices of which `points` basis points end in half a cent, one after an even and one after an odd cent. Or None."""
    step = 10000 // gcd(points, 10000)
    first = next((price for price in range(1, step + 1) if price * points % 10000 == 5000), None) if step % 2 == 0 else None
    if first is None:
        return None
    first += step * rng.randint(0, 3)
    return [first, first + step]


def _double(data, invoice, own, rng):
    products = sorted({line["product"] for line in invoice["lines"]})
    renamed = dict(zip(products, _new_products(invoice, len(products))))
    return [{**line, "product": renamed[line["product"]]} for line in invoice["lines"]]


def _refund(data, invoice, own, rng):
    goods = [line for line in invoice["lines"] if line["quantity"] > 0]
    if not goods:
        return None
    line = rng.choice(goods)
    quantity = rng.choice([line["quantity"], rng.randint(1, 10000), rng.randint(1, 20)])
    return [_line(line["product"], -quantity, _whole_price(own, rng), _some_class(invoice, rng))]


def _cancel(data, invoice, own, rng):
    first = data["tiers"][0]
    if first["discount"]:
        return None
    one, two = _new_products(invoice, 2)
    tax_class = _some_class(invoice, rng)
    prices = _half_prices(own, rng)
    if prices and rng.random() < 0.5:
        return [_line(one, 1, prices[0], tax_class), _line(one, -1, prices[0], tax_class),
                _line(two, 1, prices[1], tax_class), _line(two, -1, prices[1], tax_class)]
    most = min(first["up_to"] or 9, 9)
    a, b, price = rng.randint(1, most), rng.randint(1, most), _whole_price(own, rng)
    return [_line(one, a, price, tax_class), _line(two, b, price, tax_class), _line(two, -a - b, price, tax_class)]


def _halves(data, invoice, own, rng):
    volume = data["tiers"][0]["discount"]
    if own and volume or rng.random() < 0.3:
        prices, quantity = _half_prices(own, rng), -1
    else:
        prices, quantity = _half_prices(own + volume, rng), 1
    if not prices:
        return None
    return [_line(product, quantity, price, _some_class(invoice, rng))
            for product, price in zip(_new_products(invoice, 2), prices)]


def _free(data, invoice, own, rng):
    tax_class = rng.choice(sorted(data["tax_rates"]))
    if rng.random() < 0.5:
        return [_line(_new_products(invoice, 1)[0], rng.randint(1, 10000), 0, tax_class)]
    return [_line(rng.choice(invoice["lines"])["product"], -rng.randint(1, 10000), 0, tax_class)]


def _compare_lines(edit, data, invoice, old, invoice_now, now):
    # Kind 3. No amount depends on the order of the lines, of customers or of tax_rates.
    if edit is None:
        return _same(old, now)
    minimum_class = data["minimum"]["tax_class"]
    taxes, taxes_now = dict(old["taxes"]), dict(now["taxes"])

    if edit == "double":
        # Kind 3. Every line comes again under a new product name. "The volume of a product" is per product, and both
        # discounts are worked out and rounded per line, so each line keeps its net amount and the subtotal doubles.
        if _subtotal(now) != 2 * _subtotal(old):
            return "every line twice must double the subtotal"
        # Kind 3. The taxable amounts double too, and the tax is "rounded once to the nearest cent".
        if any(abs(taxes_now[c] - 2 * tax) > 1 for c, tax in taxes.items() if c != minimum_class):
            return "every line twice must double each tax, to within a cent"
        return None

    key = lambda line: (line["product"], line["quantity"], line["unit_price"], line["tax_class"])
    added = list((Counter(map(key, invoice_now["lines"])) - Counter(map(key, invoice["lines"]))).elements())
    gross = sum(quantity * price for _, quantity, price, _ in added)
    own = next(c["discount"] for c in data["customers"] if c["id"] == invoice["customer"])
    # At most one of the two discounts of an added line with a price is above 0.
    points = own + data["tiers"][0]["discount"] if edit == "halves" and added[0][1] > 0 else own
    # Kind 3. The added lines leave the volumes of the other lines alone ("credit lines left out"). Their own discount
    # comes to whole cents, or to halves of which "an exact half goes to the even cent" sends one up and one down, or
    # belongs to a line and its opposite. So the subtotal moves by their gross amount less that discount.
    if (_subtotal(now) - _subtotal(old)) * 10000 != gross * (10000 - points):
        return "the subtotal must move by the added lines less their discount"
    # Kind 3. "Tax is worked out per invoice and tax class": other classes keep their tax.
    touched = {tax_class for *_, tax_class in added} | {minimum_class}
    if any(taxes_now.get(c) != tax for c, tax in taxes.items() if c not in touched):
        return "the tax of a class without a new line must stay"
    # Kind 3. Added lines that come to nothing in one class change no amount; a new class only adds a pair with tax 0.
    if gross == 0 and _has_goods(invoice) == _has_goods(invoice_now):
        kept = [pair for pair in now["taxes"] if pair[0] in taxes]
        return _same(old, {**now, "taxes": kept})
    return None


# --- tiers: other discounts in tiers that at least one invoice doesn't use ---


def _used_tiers(data, invoice):
    volumes = Counter()
    for line in invoice["lines"]:
        if line["quantity"] > 0:
            volumes[line["product"]] += line["quantity"]
    bounds = [tier["up_to"] for tier in data["tiers"][:-1]]
    return {sum(bound < volume for bound in bounds) for volume in volumes.values()}


def _change_tiers(data, rng):
    count = len(data["tiers"])
    spared = [used for used in (_used_tiers(data, invoice) for invoice in data["invoices"]) if len(used) < count]
    if not spared:
        return None
    spared = rng.choice([used for used in spared if used] or spared)
    for n, tier in enumerate(data["tiers"]):
        if n not in spared:
            tier["discount"] = (tier["discount"] + rng.randint(15, 85) * 100) % 10001
    return "tiers"


def _compare_tiers(data, invoice, old, changed, now):
    # Kind 3. A line gets "the discount of the tier its product's volume falls in, on its whole gross amount", and
    # "Credit lines get no volume discount": the discount of a tier without a volume of this invoice has no effect on it.
    if all(data["tiers"][n] == changed["tiers"][n] for n in _used_tiers(data, invoice)):
        return _same(old, now)
    return None


# --- minimum: a higher minimum.amount ---


def _change_minimum(data, rng):
    room = 1000000 - data["minimum"]["amount"]
    if not room:
        return None
    data["minimum"]["amount"] += min(room, rng.choice([rng.randint(1, 500), rng.randint(500, 20000), rng.randint(20000, 1000000)]))
    return "minimum"


def _compare_minimum(data, invoice, old, changed, now):
    # Kind 3. "An invoice that has only credit lines gets no top-up": the minimum has no effect on it.
    if not _has_goods(invoice):
        return _same(old, now)
    rise = changed["minimum"]["amount"] - data["minimum"]["amount"]
    # Kind 3. The subtotal is "the sum of the net amounts of its lines", whatever the minimum is.
    if _subtotal(now) != _subtotal(old):
        return "the subtotal must not depend on the minimum"
    # Kind 3. The top-up is "equal to the difference" to minimum.amount, so one that was there grows as much as the minimum.
    if old["top_up"] > 0 and now["top_up"] != old["top_up"] + rise:
        return "the top-up must rise with the minimum"
    # Kind 3. The same rule: a subtotal that had reached the old minimum lacks at most the rise.
    if old["top_up"] == 0 and now["top_up"] > rise:
        return "the new top-up is more than the rise of the minimum"
    # Kind 3. "The top-up is a net amount in the tax class minimum.tax_class": other classes keep their tax.
    own = data["minimum"]["tax_class"]
    if [pair for pair in old["taxes"] if pair[0] != own] != [pair for pair in now["taxes"] if pair[0] != own]:
        return "the minimum must not change the tax of another class"
    return None


# --- rates: every tax rate becomes 100 % or 50 % ---


def _change_rates(data, rng):
    rate = rng.choice([10000, 5000])
    data["tax_rates"] = {name: rate for name in data["tax_rates"]}
    return "rates"


def _compare_rates(data, invoice, old, changed, now):
    # Kind 3. Subtotal and top-up don't depend on tax rates.
    if (old["net"], old["top_up"]) != (now["net"], now["top_up"]):
        return "net and top-up must not depend on the tax rates"
    # Kind 3. "A class appears once, also when its tax is 0": the rates have no effect on which classes are listed.
    if [pair[0] for pair in old["taxes"]] != [pair[0] for pair in now["taxes"]]:
        return "the listed classes must not depend on the tax rates"
    rate = changed["tax_rates"][data["minimum"]["tax_class"]]
    # Kind 3. "its taxable amount times its rate": a tax changes in proportion to the rate, here to within a cent each.
    for (name, tax), (_, tax_now) in zip(old["taxes"], now["taxes"]):
        if abs(tax * rate - tax_now * data["tax_rates"][name]) > rate + data["tax_rates"][name]:
            return f"the tax of {name} must change in proportion to its rate"
    total = sum(tax for _, tax in now["taxes"])
    if rate == 10000:
        # Kind 2. The taxable amounts are the net amounts of the lines plus the top-up; at 100 % the taxes add up to net.
        return None if total == now["net"] else "at 100 % the taxes must add up to net"
    # Kind 3. At 50 % the taxes are half of net, but for the rounding; a bound with room for each class.
    if abs(2 * total - now["net"]) > len(now["taxes"]) + 2:
        return "at 50 % the taxes must be about half of net"
    # Kind 3. "An exact half goes away from zero, for negative amounts as well": rounding a half never makes a tax smaller.
    if all(line["quantity"] > 0 for line in invoice["lines"]) and 2 * total < now["net"]:
        return "at 50 % the taxes must be at least half of net"
    if not _has_goods(invoice) and 2 * total > now["net"]:
        return "at 50 % the taxes of credits must be at least half of net in size"
    return None


# --- customers: for some customers the part left after the own discount is halved ---


def _change_customers(data, rng):
    able = [customer for customer in data["customers"] if customer["discount"] % 2 == 0 and customer["discount"] < 10000]
    if not able:
        return None
    for customer in rng.sample(able, rng.randint((len(able) + 1) // 2, len(able))):
        customer["discount"] = (10000 + customer["discount"]) // 2
    return "customers"


def _compare_customers(data, invoice, old, changed, now):
    one, two = (next(c for c in d["customers"] if c["id"] == invoice["customer"]) for d in (data, changed))
    # Kind 3. Only "the customer's own discount" applies: another customer's has no effect.
    if one == two:
        return _same(old, now)
    # Kind 3. The discount "applies to every line, credit lines included" and is "worked out on what is left" after the
    # volume discount: half the part left halves every net amount, with half a cent of rounding per line each time.
    if 2 * abs(2 * _subtotal(now) - _subtotal(old)) > 3 * len(invoice["lines"]):
        return "half the part left after the customer discount must halve the subtotal"
    return None


COMPARE = {"tiers": _compare_tiers, "minimum": _compare_minimum, "rates": _compare_rates, "customers": _compare_customers}
