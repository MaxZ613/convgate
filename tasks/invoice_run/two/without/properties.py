"""Properties of an invoice run. Kinds as in the brief: 1 fact, 2 conserved total, 3 effect of a known change."""
import copy

FULL = 10000


# ---- reading the input ----

def _gross(line):
    return line["quantity"] * line["unit_price"]


def _only_credit(invoice):
    return all(line["quantity"] < 0 for line in invoice["lines"])


def _volumes(invoice):
    volumes = {}
    for line in invoice["lines"]:
        if line["quantity"] > 0:
            volumes[line["product"]] = volumes.get(line["product"], 0) + line["quantity"]
    return volumes.values()


def _uses(invoice, low, high):
    """Is a volume of the invoice above low, up to and including high?"""
    return any(low < volume and (high is None or volume <= high) for volume in _volumes(invoice))


def _tier_ranges(tiers):
    return list(zip([0] + [tier["up_to"] for tier in tiers[:-1]], [tier["up_to"] for tier in tiers]))


def _subtotal(result):
    return result["net"] - result["top_up"]


def _by_id(output):
    return {result["id"]: result for result in output}


# ---- one input and its output ----

def check(data, output):
    # Kind 1, shape: "A list with one object per invoice", and all amounts are integers.
    if type(output) is not list or len(output) != len(data["invoices"]):
        return "not a list with one object per invoice"
    for result in output:
        if type(result) is not dict or set(result) != {"id", "top_up", "net", "taxes", "total"}:
            return "an object does not have the keys id, top_up, net, taxes and total"
        if type(result["id"]) is not str:
            return "an id is not a string"
        if any(type(result[key]) is not int for key in ("top_up", "net", "total")):
            return "an amount is not an integer"
        if type(result["taxes"]) is not list:
            return "taxes is not a list"
        for pair in result["taxes"]:
            if type(pair) is not list or len(pair) != 2 or type(pair[0]) is not str or type(pair[1]) is not int:
                return "taxes does not hold pairs of a tax class and an integer"

    # Kind 1, no repeats and names from the input: one object per invoice.
    invoices = {invoice["id"]: (n, invoice) for n, invoice in enumerate(data["invoices"])}
    if {result["id"] for result in output} != set(invoices):
        return "the ids are not those of the invoices"

    # Kind 1, order: by customer in the order of `customers`, newest first, the same day in input order.
    place = {customer["id"]: n for n, customer in enumerate(data["customers"])}
    for one, two in zip(output, output[1:]):
        (n, first), (m, second) = invoices[one["id"]], invoices[two["id"]]
        if place[first["customer"]] > place[second["customer"]]:
            return "customers are not in the order of the input"
        if first["customer"] == second["customer"]:
            if first["issued"] < second["issued"]:
                return "a customer's invoices are not newest first"
            if first["issued"] == second["issued"] and n > m:
                return "invoices of the same day are not in input order"

    for result in output:
        reason = _check_invoice(data, invoices[result["id"]][1], result)
        if reason:
            return f"invoice {result['id']}: {reason}"
    return _check_same_class(data, output)


def _check_invoice(data, invoice, result):
    names = [name for name, _ in result["taxes"]]
    minimum = data["minimum"]
    # Kind 1, order and no repeats: a class appears once, in alphabetical order.
    if any(a >= b for a, b in zip(names, names[1:])):
        return "tax classes are repeated or not in alphabetical order"
    # Kind 1, names: each class that has a line has a pair, also when its tax is 0.
    if any(line["tax_class"] not in names for line in invoice["lines"]):
        return "a tax class of a line is missing"
    # Kind 1, names: a class without a line can only come from the top-up.
    if set(names) - {line["tax_class"] for line in invoice["lines"]} - {minimum["tax_class"]}:
        return "a tax class that has no line"
    if minimum["tax_class"] not in {line["tax_class"] for line in invoice["lines"]}:
        # Kind 1, names: minimum.tax_class has a pair if the top-up is above 0, and without a line only then.
        if (minimum["tax_class"] in names) != (result["top_up"] > 0):
            return "the tax class of the minimum does not fit the top-up"

    # Kind 2: total is net plus all the taxes.
    if result["total"] != result["net"] + sum(tax for _, tax in result["taxes"]):
        return "total is not net plus taxes"

    # Kind 1, bound: a top-up is never negative.
    if result["top_up"] < 0:
        return "a negative top-up"
    # Kind 1, bound: discounts are 0 to 100 %, so a line's net amount lies between 0 and its gross amount.
    grosses = [_gross(line) for line in invoice["lines"]]
    if not sum(g for g in grosses if g < 0) <= _subtotal(result) <= sum(g for g in grosses if g > 0):
        return "the subtotal is outside what the gross amounts allow"
    if _only_credit(invoice):
        # Kind 1, bound: only credit lines and no top-up can't give a positive net.
        if result["net"] > 0:
            return "a positive net with only credit lines"
    # Kind 1, bound: a subtotal below the minimum is topped up.
    elif result["net"] < minimum["amount"]:
        return "net is below the minimum"

    # Kind 1, bound: rates are 0 to 100 %, so a tax is no larger than the amounts in its class.
    for name, tax in result["taxes"]:
        own = [_gross(line) for line in invoice["lines"] if line["tax_class"] == name]
        extra = result["top_up"] if name == minimum["tax_class"] else 0
        if not sum(g for g in own if g < 0) <= tax <= sum(g for g in own if g > 0) + extra:
            return f"the tax of {name} is outside what its amounts allow"
    return None


def _check_same_class(data, output):
    # Kind 1, order: tax depends only on the taxable amount of the class. If an invoice has one class, that amount is
    # its net, so among such invoices of a class equal nets have equal taxes and a larger net no smaller tax.
    single = {}
    for result in output:
        if len(result["taxes"]) == 1:
            name, tax = result["taxes"][0]
            single.setdefault(name, []).append((result["net"], tax))
    for name, pairs in single.items():
        pairs.sort()
        for (net, tax), (more, other) in zip(pairs, pairs[1:]):
            if tax > other or net == more and tax != other:
                return f"nets {net} and {more}, all in {name}, have taxes {tax} and {other}"
    return None


# ---- changed inputs ----

def changes(data, rng):
    made = [("invoices added, other minimum", _add_invoices(data, rng))]
    other = _other_tiers(data, rng)
    if other:
        made.append(("discounts of some tiers", other))
    made.append(("rest of the tax rates", _rest_of_rates(data, rng)))
    made.append(("rest of the tier discounts", _rest_of_tiers(data)))
    return made


def compare(name, data, output, changed, changed_output):
    before, after = _by_id(output), _by_id(changed_output)
    if name == "invoices added, other minimum":
        return _compare_minimum(data, before, changed, after) or _compare_added(data, before, changed, after)
    if name == "discounts of some tiers":
        return _compare_other_tiers(data, before, changed, after)
    if name == "rest of the tax rates":
        return _compare_rest_of_rates(data, before, after)
    if name == "rest of the tier discounts":
        return _compare_rest_of_tiers(data, before, after)
    return None


def _prefix(data):
    """The start of the ids of added invoices and customers. No id of the input starts with it."""
    prefix = "x"
    while any(item["id"].startswith(prefix) for item in data["invoices"] + data["customers"]):
        prefix += "x"
    return prefix


def _parts(invoice):
    """The lines in groups that don't touch each other: the charges of one product, or one credit line."""
    charges, credits = {}, []
    for line in invoice["lines"]:
        if line["quantity"] > 0:
            charges.setdefault(line["product"], []).append(line)
        else:
            credits.append([line])
    return [*charges.values(), *credits]


def _add_invoices(data, rng):
    changed, prefix = copy.deepcopy(data), _prefix(data)
    room = 40 - len(data["invoices"])
    added = []

    def add(name, customer, lines):
        dates = [invoice["issued"] for invoice in data["invoices"]] + ["2024-02-29"]
        added.append({"id": prefix + name, "customer": customer, "issued": rng.choice(dates),
                      "lines": copy.deepcopy(lines)})

    amount = data["minimum"]["amount"]
    if amount == 0 or amount < 1000000 and rng.random() < 0.5:
        changed["minimum"]["amount"] = min(1000000, amount + rng.choice([1, rng.randint(1, 500), rng.randint(500, 20000)]))
    else:
        changed["minimum"]["amount"] = rng.randint(0, amount - 1)

    if data["invoices"] and len(data["customers"]) <= 18:
        partial = [c for c in data["customers"] if 0 < c["discount"] < FULL] or data["customers"]
        customer = rng.choice(partial)
        zero, rest = prefix + "zero", prefix + "rest"
        for one in ({"id": zero, "discount": 0}, {"id": rest, "discount": FULL - customer["discount"]}):
            changed["customers"].insert(rng.randint(0, len(changed["customers"])), one)

        source = rng.choice(data["invoices"])
        rated = [name for name, rate in data["tax_rates"].items() if 0 < rate < FULL] or list(data["tax_rates"])
        tax_class = rng.choice(rated)
        total = sum(abs(_gross(line)) for line in source["lines"])
        if room >= 2 and total <= 1000000:
            add("many", zero, [{**line, "quantity": -abs(line["quantity"]), "tax_class": tax_class}
                               for line in source["lines"]])
            add("one", zero, [{**source["lines"][0], "quantity": -1, "unit_price": total, "tax_class": tax_class}])

        lines = [line for invoice in data["invoices"] for line in invoice["lines"]]
        rng.shuffle(lines)
        lines[2:] = sorted(lines[2:], key=lambda line: _gross(line) * customer["discount"] % FULL != FULL // 2)
        for n, line in enumerate(lines[:5]):
            if room - len(added) >= 3:
                add(f"own{n}", customer["id"], [line])
                add(f"zero{n}", zero, [line])
                add(f"rest{n}", rest, [line])

    if data["customers"] and room > len(added):
        add("free", rng.choice(data["customers"])["id"],
            [{"product": "free", "quantity": 1, "unit_price": 0, "tax_class": data["minimum"]["tax_class"]}])

    sources = [n for n, invoice in enumerate(data["invoices"]) if len(_parts(invoice)) > 1]
    for n in rng.sample(sources, len(sources)):
        parts = _parts(data["invoices"][n])
        if len(parts) <= min(room - len(added), 12):
            for m, part in enumerate(parts):
                add(f"split{n}part{m}", data["invoices"][n]["customer"], part)

    for invoice in added:
        changed["invoices"].insert(rng.randint(0, len(changed["invoices"])), invoice)
    return changed


def _compare_minimum(data, before, changed, after):
    more = changed["minimum"]["amount"] - data["minimum"]["amount"]
    tax_class = data["minimum"]["tax_class"]
    rate = data["tax_rates"][tax_class]
    for invoice in data["invoices"]:
        old, new = before[invoice["id"]], after[invoice["id"]]
        # Kind 3: everything is worked out per invoice, so added invoices and customers have no effect on the others,
        # and neither they nor the minimum have one on a subtotal.
        if _subtotal(old) != _subtotal(new):
            return f"invoice {invoice['id']}: another subtotal after invoices were added and the minimum changed"
        # Kind 3: an invoice with only credit lines gets no top-up, so the minimum has no effect on it.
        if _only_credit(invoice):
            if old != new:
                return f"invoice {invoice['id']}: only credit lines, but the minimum has an effect"
            continue
        # Kind 3: the top-up is the difference to the minimum, so it moves with the minimum, and ends at 0.
        if old["top_up"] > 0 and new["top_up"] != max(0, old["top_up"] + more):
            return f"invoice {invoice['id']}: the top-up does not move with the minimum"
        # Kind 3: without a top-up, a higher minimum adds at most the increase and a lower one adds nothing.
        if old["top_up"] == 0 and new["top_up"] > max(0, more):
            return f"invoice {invoice['id']}: the top-up grows by more than the minimum"
        # Kind 3: the top-up is taxed in minimum.tax_class only, so the other taxes stay.
        old_taxes, new_taxes = dict(old["taxes"]), dict(new["taxes"])
        if ({n: t for n, t in old_taxes.items() if n != tax_class}
                != {n: t for n, t in new_taxes.items() if n != tax_class}):
            return f"invoice {invoice['id']}: the minimum changes the tax of another class"
        # Kind 3: the tax of that class moves by the rate times the change of the top-up, give or take two roundings.
        step = new["top_up"] - old["top_up"]
        moved = new_taxes.get(tax_class, 0) - old_taxes.get(tax_class, 0)
        if abs(moved * FULL - step * rate) > (FULL if step else 0):
            return f"invoice {invoice['id']}: the top-up is not taxed at the rate of its class"
    return None


def _compare_added(data, before, changed, after):
    prefix = _prefix(data)

    # Kind 3: credit lines without any discount, all in one class, put together into one line of the same gross amount.
    # Tax is rounded once per class, so nothing changes.
    many, one = after.get(prefix + "many"), after.get(prefix + "one")
    if many and any(many[key] != one[key] for key in ("top_up", "net", "taxes", "total")):
        return "credit lines and one credit line of the same amount give different invoices"

    # Kind 2: a line's amount after the volume discount is split by a customer discount and by the rest to 100 %. Rounded
    # to the nearest cent with halves to even, the two parts add up to an even amount exactly and to an odd one within a cent.
    for n in range(5):
        if prefix + f"own{n}" in after:
            own, zero, rest = (_subtotal(after[prefix + f"{who}{n}"]) for who in ("own", "zero", "rest"))
            if abs(own + rest - zero) > zero % 2:
                return f"a line of {zero} is split by the customer discount into {own} and {rest}"

    # Kind 2: the volume is per product and leaves credit lines out, and discounts are rounded per line. So the subtotals
    # of an invoice split up by product, with each credit line on its own, add up to its subtotal.
    for n, invoice in enumerate(data["invoices"]):
        parts = [prefix + f"split{n}part{m}" for m in range(len(_parts(invoice)))]
        if parts[0] in after and sum(_subtotal(after[part]) for part in parts) != _subtotal(before[invoice["id"]]):
            return f"invoice {invoice['id']}: split by product, the subtotals do not add up"
    return None


def _other_tiers(data, rng):
    ranges = _tier_ranges(data["tiers"])
    used = [{n for n, bounds in enumerate(ranges) if _uses(invoice, *bounds)} for invoice in data["invoices"]]
    unused = [set(range(len(ranges))) - tiers for tiers in used if tiers]
    unused = [tiers for tiers in unused if tiers]
    if not unused:
        return None
    chosen = sorted(rng.choice(unused))
    if rng.random() < 0.5:
        chosen = [rng.choice(chosen)]
    changed = copy.deepcopy(data)
    for n in chosen:
        tier = changed["tiers"][n]
        tier["discount"] = (tier["discount"] + rng.randint(2000, 8000)) % (FULL + 1)
    for invoice in changed["invoices"]:
        rng.shuffle(invoice["lines"])
    return changed


def _compare_other_tiers(data, before, changed, after):
    # Kind 3: a line gets the discount of the tier its product's volume falls in, on its whole gross amount. The discount
    # of a tier that no volume of the invoice falls in has no effect, and neither has the order of the lines.
    altered = [bounds for bounds, old, new in zip(_tier_ranges(data["tiers"]), data["tiers"], changed["tiers"])
               if old["discount"] != new["discount"]]
    for invoice in data["invoices"]:
        if not any(_uses(invoice, *bounds) for bounds in altered) and before[invoice["id"]] != after[invoice["id"]]:
            return f"invoice {invoice['id']}: changed by the discount of a tier it has no volume in"
    return None


def _rest_of_rates(data, rng):
    changed = copy.deepcopy(data)
    changed["tax_rates"] = {name: FULL - rate for name, rate in data["tax_rates"].items()}
    for invoice in changed["invoices"]:
        rng.shuffle(invoice["lines"])
    return changed


def _compare_rest_of_rates(data, before, after):
    for invoice in data["invoices"]:
        old, new = before[invoice["id"]], after[invoice["id"]]
        # Kind 3: tax rates and the order of the lines have no effect on net and top-up, nor on which classes are taxed.
        if (old["net"], old["top_up"]) != (new["net"], new["top_up"]):
            return f"invoice {invoice['id']}: tax rates change the net or the top-up"
        if [name for name, _ in old["taxes"]] != [name for name, _ in new["taxes"]]:
            return f"invoice {invoice['id']}: tax rates change the list of classes"
        # Kind 2: the taxes at a rate and at the rest to 100 % share out the taxable amount. Each is rounded once with
        # halves away from zero, so a class can only gain, by at most a cent. The taxable amounts add up to net.
        sums = [a + b for (_, a), (_, b) in zip(old["taxes"], new["taxes"])]
        if not -sum(s < 0 for s in sums) <= sum(sums) - old["net"] <= sum(s > 0 for s in sums):
            return f"invoice {invoice['id']}: taxes at the rates and at the rest to 100 % do not share out the net"
    return None


def _rest_of_tiers(data):
    changed = copy.deepcopy(data)
    for tier in changed["tiers"]:
        tier["discount"] = FULL - tier["discount"]
    return changed


def _compare_rest_of_tiers(data, before, after):
    discounts = {customer["id"]: customer["discount"] for customer in data["customers"]}
    for invoice in data["invoices"]:
        old, new = before[invoice["id"]], after[invoice["id"]]
        # Kind 3: credit lines get no volume discount, so the tiers have no effect on an invoice with nothing else.
        if _only_credit(invoice):
            if old != new:
                return f"invoice {invoice['id']}: only credit lines, but the tiers have an effect"
            continue
        # Kind 2: what is left after a tier discount and after the rest to 100 % adds up to the gross amount of a charge.
        # Credit lines count in full both times. Halves go to even, so without a customer discount only odd amounts can be
        # a cent off; with one, each line can be off by its roundings.
        whole = sum(_gross(line) * (1 if line["quantity"] > 0 else 2) for line in invoice["lines"])
        discount = discounts[invoice["customer"]]
        if discount == 0:
            slack = sum(_gross(line) % 2 for line in invoice["lines"] if line["quantity"] > 0)
        else:
            slack = 2 * len(invoice["lines"])
        if abs((_subtotal(old) + _subtotal(new)) * FULL - whole * (FULL - discount)) > slack * FULL:
            return f"invoice {invoice['id']}: tier discounts and the rest to 100 % do not share out the gross amounts"
    return None
