"""What must hold for every right answer, without a reference answer. Kinds 1, 2 and 3 are those of BRIEF.md."""
from copy import deepcopy

KEYS = {"id", "top_up", "net", "taxes", "total"}


def check(data, output):
    invoices = {invoice["id"]: invoice for invoice in data["invoices"]}
    # Kind 1. "A list with one object per invoice", with the stated keys; "All amounts are integers".
    if type(output) is not list or len(output) != len(invoices):
        return "not a list with one object per invoice"
    for got in output:
        if type(got) is not dict or set(got) != KEYS:
            return "an entry is not an object with the stated keys"
        if type(got["id"]) is not str or got["id"] not in invoices:
            return "an id that no invoice has"
        if any(type(got[key]) is not int for key in ("top_up", "net", "total")):
            return f"{got['id']}: an amount is not an integer"
        if type(got["taxes"]) is not list or not all(
                type(pair) is list and len(pair) == 2 and type(pair[0]) is str and type(pair[1]) is int for pair in got["taxes"]):
            return f"{got['id']}: taxes is not a list of pairs of a tax class and an integer"
    if len({got["id"] for got in output}) < len(output):
        return "an invoice is listed twice"

    # Kind 1. "grouped by customer, in the order of customers ... by issued, newest first, and invoices issued on the same day
    # keep the order they have in the input".
    customers = [customer["id"] for customer in data["customers"]]
    places = {invoice["id"]: n for n, invoice in enumerate(data["invoices"])}
    for one, two in zip(output, output[1:]):
        a, b = invoices[one["id"]], invoices[two["id"]]
        if customers.index(a["customer"]) > customers.index(b["customer"]):
            return f"{a['id']} and {b['id']}: not in the order of customers"
        if a["customer"] == b["customer"]:
            if a["issued"] < b["issued"]:
                return f"{a['id']} and {b['id']}: not newest first"
            if a["issued"] == b["issued"] and places[a["id"]] > places[b["id"]]:
                return f"{a['id']} and {b['id']}: same day, not in input order"

    for got in output:
        name, lines = got["id"], invoices[got["id"]]["lines"]
        listed, on_lines = [pair[0] for pair in got["taxes"]], {line["tax_class"] for line in lines}
        # Kind 1. "A class appears once ... in alphabetical order of the tax class, digits before letters".
        if any(a >= b for a, b in zip(listed, listed[1:])):
            return f"{name}: tax classes repeated or not in alphabetical order"
        # Kind 1. "one pair for each tax class that has at least one line on the invoice ... also when its tax is 0".
        if not on_lines <= set(listed):
            return f"{name}: a tax class of a line is missing"
        # Kind 1. "and one for minimum.tax_class if the top-up is above 0".
        if got["top_up"] > 0 and data["minimum"]["tax_class"] not in listed:
            return f"{name}: the tax class of the top-up is missing"
        # Kind 1. The same rule: no other class is named.
        if not set(listed) <= on_lines | ({data["minimum"]["tax_class"]} if got["top_up"] > 0 else set()):
            return f"{name}: a tax class that has no line and no top-up"
        # Kind 1. The top-up is a difference to a higher amount, or 0.
        if got["top_up"] < 0:
            return f"{name}: negative top-up"
        # Kind 1. "If it is below minimum.amount, the invoice gets a top-up"; not for an invoice of credit lines only.
        if not _only_credit(invoices[name]) and got["net"] < data["minimum"]["amount"]:
            return f"{name}: net is below the minimum"
        # Kind 2. "total is net plus all the taxes".
        if got["total"] != got["net"] + sum(tax for _, tax in got["taxes"]):
            return f"{name}: total is not net plus the taxes"
    return None


def changes(data, rng):
    made = [("same amounts", _same_amounts(data, rng))]
    others = [("higher minimum", _higher_minimum(data, rng)), ("full tax", _full_tax(data)), ("credit line", _credit_line(data, rng)),
              ("no own discount", _no_own_discount(data)), ("no volume discount", _no_volume_discount(data))]
    others = [(name, changed) for name, changed in others if changed is not None]
    return made + rng.sample(others, min(3, len(others)))


def compare(name, data, output, changed, changed_output):
    before, after = ({got["id"]: got for got in answer} for answer in (output, changed_output))
    if before.keys() != after.keys():
        return f"{name}: other invoices in the answer"
    own = {customer["id"]: customer["discount"] for customer in data["customers"]}
    rule = {"same amounts": _cmp_same, "higher minimum": _cmp_minimum, "full tax": _cmp_full_tax, "credit line": _cmp_credit_line,
            "no own discount": _cmp_own, "no volume discount": _cmp_volume}[name]
    new = {invoice["id"]: invoice for invoice in changed["invoices"]}
    for invoice in data["invoices"]:
        key = invoice["id"]
        reason = rule(data, invoice, own[invoice["customer"]], before[key], changed, new[key], after[key])
        if reason:
            return f"{name}, {key}: {reason}"
    return None


def _only_credit(invoice):
    return all(line["quantity"] < 0 for line in invoice["lines"])


def _subtotal(got):
    return got["net"] - got["top_up"]


def _volumes(invoice):
    volumes = {}
    for line in invoice["lines"]:
        if line["quantity"] > 0:
            volumes[line["product"]] = volumes.get(line["product"], 0) + line["quantity"]
    return volumes


def _fresh(taken, stem):
    return next(name for name in (f"{stem}{n}" for n in range(100)) if name not in taken)


# Kind 3, no effect on any invoice's amounts. A new order of customers, invoices, lines and tax rates; new product names, as a
# volume is that "of a product on an invoice"; a customer without invoices and a tax class that nothing names; bounds of tiers moved
# past no volume, and other discounts for tiers that hold no volume, as "a tier covers the volumes above the up_to of the tier
# before it, up to and including its own up_to".
def _same_amounts(data, rng):
    new = deepcopy(data)
    volumes = sorted({volume for invoice in data["invoices"] for volume in _volumes(invoice).values()})
    tiers, low = new["tiers"], 0
    for tier, following in zip(tiers, tiers[1:]):
        bound = tier["up_to"]
        high = following["up_to"] or 10001
        down = max((v for v in volumes if v <= bound), default=bound)
        up = min((v for v in volumes if v > bound), default=bound + 6) - 1
        choices = [b for b in ((up, down) if down == bound else (down, up)) if low < b < high]
        if choices:
            tier["up_to"] = choices[0] if rng.random() < 0.8 else choices[-1]
        low = tier["up_to"]
    low = 0
    for tier in tiers:
        high = tier["up_to"]
        if not any(low < v and (high is None or v <= high) for v in volumes):
            tier["discount"] = rng.randint(0, 10000)
        low = high

    if len(new["customers"]) < 20:
        new["customers"].append({"id": _fresh({c["id"] for c in new["customers"]}, "n"), "discount": rng.randint(0, 10000)})
    if len(new["tax_rates"]) < 6:
        new["tax_rates"][_fresh(new["tax_rates"], "n")] = rng.randint(0, 10000)
    rates = list(new["tax_rates"].items())
    rng.shuffle(rates)
    new["tax_rates"] = dict(rates)
    for n, invoice in enumerate(new["invoices"]):
        products = sorted({line["product"] for line in invoice["lines"]})
        rng.shuffle(products)
        for line in invoice["lines"]:
            line["product"] = f"q{n}x{products.index(line['product'])}"
        rng.shuffle(invoice["lines"])
    rng.shuffle(new["customers"])
    rng.shuffle(new["invoices"])
    return new


def _cmp_same(data, invoice, own, old, changed, new_invoice, new):
    if old != new:
        return "the amounts differ after a change that has no effect on them"


def _higher_minimum(data, rng):
    room = 1000000 - data["minimum"]["amount"]
    if not room or not data["invoices"]:
        return None
    new = deepcopy(data)
    new["minimum"]["amount"] += min(room, rng.choice([rng.randint(1, 500), rng.randint(500, 50000)]))
    return new


def _cmp_minimum(data, invoice, own, old, changed, new_invoice, new):
    step = changed["minimum"]["amount"] - data["minimum"]["amount"]
    # Kind 3. "An invoice that has only credit lines gets no top-up", so a higher minimum has no effect on it.
    if _only_credit(invoice):
        return "an invoice of credit lines only depends on the minimum" if old != new else None
    # Kind 3. The subtotal is the sum of the net amounts of the lines, which don't change.
    if _subtotal(old) != _subtotal(new):
        return "net without the top-up depends on the minimum"
    # Kind 3. The top-up is "equal to the difference", so one that was there grows by as much as the minimum.
    grown = new["top_up"] - old["top_up"]
    if old["top_up"] > 0 and grown != step:
        return "the top-up does not grow with the minimum"
    # Kind 3. The same rule: any other top-up grows by no more than the minimum.
    if not 0 <= grown <= step:
        return "the top-up falls, or grows by more than the minimum"
    # Kind 3. "The top-up is a net amount in the tax class minimum.tax_class": other taxes stay, and that one grows by the
    # rate on the growth, to within the two roundings.
    top_class = data["minimum"]["tax_class"]
    old_taxes, new_taxes = dict(old["taxes"]), dict(new["taxes"])
    old_tax, new_tax = old_taxes.pop(top_class, 0), new_taxes.pop(top_class, 0)
    if old_taxes != new_taxes:
        return "the tax of a class without the top-up depends on the minimum"
    if abs((new_tax - old_tax) * 10000 - grown * data["tax_rates"][top_class]) > 10000:
        return "the tax does not grow with the top-up"


def _full_tax(data):
    if not data["invoices"] or all(rate == 10000 for rate in data["tax_rates"].values()):
        return None
    new = deepcopy(data)
    new["tax_rates"] = dict.fromkeys(new["tax_rates"], 10000)
    return new


def _cmp_full_tax(data, invoice, own, old, changed, new_invoice, new):
    # Kind 3. Net amounts and the top-up don't depend on tax rates.
    if (old["top_up"], old["net"]) != (new["top_up"], new["net"]):
        return "net or the top-up depends on the tax rates"
    # Kind 2. At 100 % the taxes are the taxable amounts, which add up to the lines and the top-up, so to net.
    if sum(tax for _, tax in new["taxes"]) != new["net"]:
        return "at 100 % the taxes don't add up to net"
    # Kind 3. "one pair for each tax class ...", whatever its rate.
    if [name for name, _ in old["taxes"]] != [name for name, _ in new["taxes"]]:
        return "the classes listed depend on the tax rates"
    for (name, tax), (_, full) in zip(old["taxes"], new["taxes"]):
        rate, size = data["tax_rates"][name], tax if full >= 0 else -tax
        # Kind 3. "its taxable amount times its rate": from 100 % to the rate the tax scales, to within a cent.
        if abs(size * 10000 - abs(full) * rate) >= 10000:
            return f"the tax of {name} does not scale with its rate"
        # Kind 3. "An exact half goes away from zero, for negative amounts as well": the scaled tax is never short by half a cent.
        if abs(full) * rate - size * 10000 >= 5000:
            return f"the tax of {name} is short by half a cent or more"


def _credit_line(data, rng):
    new, added = deepcopy(data), False
    top = max((tier["up_to"] or 0) for tier in data["tiers"]) + 5
    for invoice in new["invoices"]:
        if len(invoice["lines"]) == 12:
            continue
        volumes = _volumes(invoice)
        product = max(volumes, key=volumes.get) if volumes else rng.choice(invoice["lines"])["product"]
        most = min(volumes.get(product, top), 10000)
        line = {"product": product, "quantity": -rng.choice([most, rng.randint(1, most)]), "unit_price": 10000,
                "tax_class": rng.choice(invoice["lines"])["tax_class"]}
        invoice["lines"].append(line)
        added = True
    return new if added else None


def _cmp_credit_line(data, invoice, own, old, changed, new_invoice, new):
    # Kind 3. An added credit line is left out of volumes and gets "no volume discount"; "the customer's own discount applies to
    # every line, credit lines included". Its price is 10000 cents, so nothing is rounded.
    if len(new_invoice["lines"]) == len(invoice["lines"]):
        return "an invoice without the added line changed" if old != new else None
    line = new_invoice["lines"][-1]
    if _subtotal(new) - _subtotal(old) != line["quantity"] * (10000 - own):
        return "an added credit line changes net by something else than its own net amount"
    # Kind 3. Tax is worked out per tax class, so classes without the added line or a top-up keep their tax.
    touched = {line["tax_class"], data["minimum"]["tax_class"]}
    if [pair for pair in old["taxes"] if pair[0] not in touched] != [pair for pair in new["taxes"] if pair[0] not in touched]:
        return "an added credit line changes the tax of another class"


def _no_own_discount(data):
    used = {invoice["customer"] for invoice in data["invoices"]}
    if not any(customer["discount"] for customer in data["customers"] if customer["id"] in used):
        return None
    new = deepcopy(data)
    for customer in new["customers"]:
        customer["discount"] = 0
    return new


def _cmp_own(data, invoice, own, old, changed, new_invoice, new):
    # Kind 3. The discount "is worked out on what is left ... after the volume discount", on every line: without it the subtotal
    # scales, to within a cent per line.
    left, given = _subtotal(new), _subtotal(new) - _subtotal(old)
    if abs(given * 10000 - left * own) >= 10000 * len(invoice["lines"]):
        return "the customer discount is not that share of what the volume discount leaves"
    if len(invoice["lines"]) > 1:
        return None
    # Kind 3. "round to the nearest cent": the discount of a single line is never short by more than half a cent.
    if left * own - given * 10000 > 5000:
        return "the customer discount is short by more than half a cent"
    # Kind 3. "an exact half goes to the even cent".
    if left * own % 10000 == 5000 and given % 2:
        return "an exact half of the customer discount went to an odd cent"


def _no_volume_discount(data):
    if not data["invoices"] or not any(tier["discount"] for tier in data["tiers"]):
        return None
    new = deepcopy(data)
    for tier in new["tiers"]:
        tier["discount"] = 0
    return new


def _cmp_volume(data, invoice, own, old, changed, new_invoice, new):
    # Kind 3. "Credit lines get no volume discount", so the tiers have no effect on an invoice of credit lines only.
    if _only_credit(invoice):
        return "an invoice of credit lines only depends on the tiers" if old != new else None
    # Kind 3. A discount on lines that are not credit lines never raises the subtotal.
    if _subtotal(old) > _subtotal(new):
        return "the volume discount raises net"
    # Kind 3. On a single line without a customer discount, what the tiers take off is the share of some tier of the table, to
    # the nearest cent, "and an exact half goes to the even cent".
    shares = {tier["discount"] for tier in data["tiers"]}
    if len(invoice["lines"]) == 1 and own == 0 and len(shares) > 1:
        full, given = _subtotal(new), _subtotal(new) - _subtotal(old)
        gaps = [abs(given * 10000 - full * share) for share in shares]
        if not any(gap < 5000 or gap == 5000 and given % 2 == 0 for gap in gaps):
            return "the volume discount is not that of any tier, rounded"
