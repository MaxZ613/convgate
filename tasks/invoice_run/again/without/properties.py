"""Properties of a right answer. Each one names its kind from the brief (1, 2 or 3) and the rule of the spec it rests on.

"Subtotal" below is always read off the output, as `net` minus `top_up`.
"""
from collections import Counter
from copy import deepcopy

KEYS = {"id", "top_up", "net", "taxes", "total"}


# ---------------------------------------------------------------- one output

def check(data, output):
    # Kind 1, shape. Output: a list with one object per invoice, all amounts integers.
    if type(output) is not list or len(output) != len(data["invoices"]):
        return "not a list with one object per invoice"
    for got in output:
        if type(got) is not dict or set(got) != KEYS:
            return "an entry does not have exactly the keys id, top_up, net, taxes and total"
        if type(got["id"]) is not str or any(type(got[key]) is not int for key in ("top_up", "net", "total")):
            return "an id is not a string or an amount is not an integer"
        if type(got["taxes"]) is not list or not all(
                type(pair) is list and len(pair) == 2 and type(pair[0]) is str and type(pair[1]) is int
                for pair in got["taxes"]):
            return f"{got['id']}: taxes is not a list of [tax class, integer]"
    # Kind 1, no repeats and names from the input. Output: one object per invoice.
    place = {invoice["id"]: n for n, invoice in enumerate(data["invoices"])}
    if {got["id"] for got in output} != set(place):
        return "the ids are not those of the invoices, each once"
    return _order(data, output, place) or next(filter(None, (
        _entry(data, data["invoices"][place[got["id"]]], got) for got in output)), None) or _across(output)


def _order(data, output, place):
    rank = {customer["id"]: n for n, customer in enumerate(data["customers"])}
    listed = [data["invoices"][place[got["id"]]] for got in output]
    for one, two in zip(listed, listed[1:]):
        # Kind 1, order. Output: grouped by customer, in the order of `customers`.
        if rank[one["customer"]] > rank[two["customer"]]:
            return f"{two['id']} is listed after an invoice of a later customer"
        # Kind 1, order. Output: a customer's invoices are listed newest first.
        if one["customer"] == two["customer"] and one["issued"] < two["issued"]:
            return f"{two['id']} is newer than the invoice before it"
        # Kind 1, order. Output: invoices issued on the same day keep the order of the input.
        if (one["customer"], one["issued"]) == (two["customer"], two["issued"]) and place[one["id"]] > place[two["id"]]:
            return f"{one['id']} and {two['id']} are of the same day and changed places"
    return None


def _entry(data, invoice, got):
    name, lines, minimum = got["id"], invoice["lines"], data["minimum"]
    classes = [pair[0] for pair in got["taxes"]]
    used = {line["tax_class"] for line in lines}
    # Kind 1, order and no repeats. Output: a class appears once, in alphabetical order, digits before letters.
    if any(one >= two for one, two in zip(classes, classes[1:])):
        return f"{name}: the tax classes are not in alphabetical order, each once"
    # Kind 1, names. Output: taxes has one pair for each class with a line on the invoice, also when its tax is 0.
    if not used <= set(classes):
        return f"{name}: a tax class of a line is missing"
    # Kind 1, names. Output: the only other class there can be is that of a top-up above 0.
    if not set(classes) <= used | {minimum["tax_class"]}:
        return f"{name}: a tax class that is on no line"
    if got["top_up"] > 0 and minimum["tax_class"] not in classes:
        return f"{name}: a top-up, but its tax class is missing"
    if got["top_up"] == 0 and set(classes) != used:
        return f"{name}: no top-up, but its tax class is listed"
    # Kind 2, total inside the output. Output: total is net plus all the taxes.
    if got["total"] != got["net"] + sum(pair[1] for pair in got["taxes"]):
        return f"{name}: total is not net plus the taxes"
    # Kind 1, bound. Minimum charge: the top-up is the difference to a higher amount, or 0.
    if got["top_up"] < 0:
        return f"{name}: a negative top-up"
    # Kind 1, bound. Minimum charge: an invoice with a line that is not a credit line does not stay below the minimum.
    if any(line["quantity"] > 0 for line in lines) and got["net"] < minimum["amount"]:
        return f"{name}: net is below the minimum"
    # Kind 1, bounds. Line amounts: discounts are 0 to 100 %, so a line's net amount lies between 0 and its gross amount.
    low, high = _span(lines)
    if not low <= _subtotal(got) <= high:
        return f"{name}: the subtotal is outside what the gross amounts allow"
    # Kind 1, bounds. Tax: rates are 0 to 100 %, so a tax lies between 0 and the largest amount its class can hold.
    for tax_class, tax in got["taxes"]:
        low, high = _span([line for line in lines if line["tax_class"] == tax_class])
        if not low <= tax <= high + (got["top_up"] if tax_class == minimum["tax_class"] else 0):
            return f"{name}: the tax of {tax_class} is outside what its lines allow"
    return None


def _across(output):
    # Kind 1, the output alone. Minimum charge: a top-up lifts every invoice to the same amount.
    if len({got["net"] for got in output if got["top_up"] > 0}) > 1:
        return "two invoices with a top-up have different net amounts"
    # Kind 1, the output alone. Tax: with one class on the invoice, net is its taxable amount. The tax depends only on that
    # amount and the rate, changes sign with it, and does not fall when it grows.
    seen = {}
    for got in output:
        if len(got["taxes"]) == 1:
            tax_class, tax = got["taxes"][0]
            sign = -1 if got["net"] < 0 else 1
            seen.setdefault(tax_class, []).append((sign * got["net"], sign * tax))
    for tax_class, pairs in seen.items():
        pairs.sort()
        for (amount, tax), (more, higher) in zip(pairs, pairs[1:]):
            if amount == more and tax != higher or tax > higher:
                return f"the taxes of {tax_class} on {amount} and {more} do not fit together"
    return None


def _span(lines):
    amounts = [line["quantity"] * line["unit_price"] for line in lines]
    return sum(a for a in amounts if a < 0), sum(a for a in amounts if a > 0)


def _subtotal(got):
    return got["net"] - got["top_up"]


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    made = [("no_effect", _no_effect(data, rng))]
    if any(_sold_without_customer_discount(data)):
        made.append(("other_share", _other_share(data)))
    return [*made, ("by_line", _copies(data, rng, ("lines", "returns"))), ("by_class", _copies(data, rng, ("classes",)))]


def compare(name, data, output, changed, changed_output):
    before = {got["id"]: got for got in output}
    after = {got["id"]: got for got in changed_output}
    if name == "no_effect":
        # Kind 3, no effect. The rules are at the steps of _no_effect.
        for key, got in before.items():
            if after[key] != got:
                return f"{key} changed, though nothing that counts for it did"
        return None
    if name in ("by_line", "by_class"):
        return _compare_copies(data, before, changed, after)
    return _compare_other_share(data, before, after)


def _fresh(data):
    """A prefix that no name in the input starts with."""
    names = [*data["tax_rates"], *(c["id"] for c in data["customers"])]
    for invoice in data["invoices"]:
        names += [invoice["id"], *(line["product"] for line in invoice["lines"])]
    prefix = "n"
    while any(name.startswith(prefix) for name in names):
        prefix += "n"
    return prefix


def _no_effect(data, rng):
    """Kind 3. Four steps that must leave every invoice as it was."""
    changed, fresh = deepcopy(data), _fresh(data)
    for invoice in changed["invoices"]:
        lines = invoice["lines"]
        # Volume discount: credit lines are left out of the volume and get no volume discount, so their product is of no account.
        for n, line in enumerate(lines):
            if line["quantity"] < 0 and rng.random() < 0.8:
                line["product"] = f"{fresh}{n}"
        # The same rule, and gross amount: a credit line at price 0 adds nothing, in a class that is there already.
        if len(lines) < 12 and rng.random() < 0.6:
            like = rng.choice(lines)
            lines.append({**like, "quantity": -rng.choice([1, abs(like["quantity"]), 10000]), "unit_price": 0})
        # Every rule for lines is about sums or about a line alone, so their order is of no account.
        rng.shuffle(lines)
    changed["tiers"] = _tiers_elsewhere(data, rng)
    return changed


def _tiers_elsewhere(data, rng):
    """Volume discount: a tier covers the volumes above the bound before it, up to and including its own. So the discount for
    volumes that no product has on any invoice is of no account."""
    volumes, quantities = set(), []
    for invoice in data["invoices"]:
        sold = Counter()
        for line in invoice["lines"]:
            if line["quantity"] > 0:
                sold[line["product"]] += line["quantity"]
                quantities.append(line["quantity"])
        volumes |= set(sold.values())
    ends = [0, *sorted(volumes)]
    gaps = [(low, min(high - 1, 10000)) for low, high in zip(ends, ends[1:]) if low < min(high - 1, 10000)]
    if ends[-1] <= 10000:
        gaps.append((ends[-1], None))
    rng.shuffle(gaps)
    if rng.random() < 0.7:
        gaps.sort(key=lambda gap: -sum(gap[0] < q and (gap[1] is None or q <= gap[1]) for q in quantities))
    tiers = data["tiers"]
    for low, high in gaps:
        cut = next(tier["discount"] for tier in tiers if tier["up_to"] is None or tier["up_to"] > low)
        new = [tier for tier in tiers if tier["up_to"] is not None and tier["up_to"] < low]
        if low:
            holds = next(tier for tier in tiers if tier["up_to"] is None or tier["up_to"] >= low)
            new.append({"up_to": low, "discount": holds["discount"]})
        new.append({"up_to": high, "discount": cut + 5000 if cut <= 5000 else cut - 5000})
        if high is not None:
            new += [tier for tier in tiers if tier["up_to"] is None or tier["up_to"] > high]
        if len(new) <= 6:
            tiers = new
    return deepcopy(tiers)


def _only(invoice, keep, tax_class):
    """The lines with all but the kept ones at price 0, and all in one class. Quantities, so also volumes, stay."""
    return [{**line, "unit_price": line["unit_price"] if keep(n, line) else 0, "tax_class": tax_class}
            for n, line in enumerate(invoice["lines"])]


def _copies(data, rng, rounds):
    """Some of the invoices, copies of them changed in known ways, and another minimum. The ids say what a copy is."""
    fresh = _fresh(data)
    discount = {customer["id"]: customer["discount"] for customer in data["customers"]}
    order = rng.sample(range(len(data["invoices"])), min(12, len(data["invoices"])))
    chosen = [deepcopy(data["invoices"][n]) for n in order]

    minimum = dict(data["minimum"])
    steps = [step * 10000 for step in (-2, -1, 1, 1, 2, 5) if 0 <= minimum["amount"] + step * 10000 <= 1000000]
    minimum["amount"] += rng.choice(steps)

    names = {minimum["tax_class"]} | {line["tax_class"] for invoice in chosen for line in invoice["lines"]}
    rates = {name: rate for name, rate in data["tax_rates"].items() if name in names}
    for name in rng.sample(sorted(names), len(names)):
        if len(rates) < 6:
            rates[fresh + name] = 10000 - data["tax_rates"][name]

    invoices, extra = list(chosen), {}
    owners = {invoice["customer"] for invoice in chosen}

    def add(group, customers=()):
        new = {name: share for name, share in customers if name not in extra}
        if len(invoices) + len(group) <= 40 and len(owners) + len(extra) + len(new) <= 20:
            invoices.extend(deepcopy(group))
            extra.update(new)

    jobs = [(round_, n, invoice) for round_ in rounds for n, invoice in zip(order, chosen)]
    rng.shuffle(jobs)
    for round_, n, invoice in jobs:
        own, group = discount[invoice["customer"]], []
        if round_ == "classes":
            for k, name in enumerate(sorted({line["tax_class"] for line in invoice["lines"]})):
                lines = _only(invoice, lambda _, line: line["tax_class"] == name, name)
                group.append({**invoice, "id": f"{fresh}{n}c{k}", "lines": lines})
                if fresh + name in rates:
                    group.append({**invoice, "id": f"{fresh}{n}t{k}",
                                  "lines": [{**line, "tax_class": fresh + name} for line in lines]})
            add(group)
        elif round_ == "lines":
            for k, line in enumerate(invoice["lines"]):
                copy = {**invoice, "id": f"{fresh}{n}l{k}", "lines": _only(invoice, lambda i, _: i == k, line["tax_class"])}
                group.append(copy)
                if own:
                    group.append({**copy, "id": f"{fresh}{n}z{k}", "customer": f"{fresh}0"})
                    group.append({**copy, "id": f"{fresh}{n}r{k}", "customer": f"{fresh}r{own}"})
            add(group, [(f"{fresh}0", 0), (f"{fresh}r{own}", 10000 - own)] if own else [])
        else:
            whole = [{**line, "quantity": -abs(line["quantity"])} for line in invoice["lines"]]
            split, room = [], 12 - len(whole)
            for line in whole:
                size = -line["quantity"]
                if size > 1 and room:
                    part, room = rng.randint(1, size - 1), room - 1
                    split += [{**line, "quantity": -part}, {**line, "quantity": part - size}]
                else:
                    split.append(line)
            if len(split) > len(whole):
                copy = {**invoice, "customer": f"{fresh}0"}
                add([{**copy, "id": f"{fresh}{n}g", "lines": whole}, {**copy, "id": f"{fresh}{n}h", "lines": split}],
                    [(f"{fresh}0", 0)])
    rng.shuffle(invoices)
    customers = [dict(customer) for customer in data["customers"] if customer["id"] in owners]
    customers += [{"id": name, "discount": share} for name, share in extra.items()]
    rng.shuffle(customers)
    return {"customers": customers, "tiers": deepcopy(data["tiers"]), "tax_rates": rates, "minimum": minimum,
            "invoices": invoices}


def _compare_copies(data, before, changed, after):
    fresh = _fresh(data)
    own = {customer["id"]: customer["discount"] for customer in data["customers"]}
    lift = data["minimum"]["tax_class"]
    for n, invoice in enumerate(data["invoices"]):
        name = invoice["id"]
        if name not in after:
            continue
        reason = _other_minimum(data, changed, invoice, before[name], after[name])
        if reason:
            return f"{name}: {reason}"

        used = sorted({line["tax_class"] for line in invoice["lines"]})
        parts = [after.get(f"{fresh}{n}c{k}") for k in range(len(used))]
        if parts[0]:
            # Kind 3 and 2, conserved. Minimum charge: the subtotal is the sum of the net amounts of the lines. The copies share
            # the lines out by class, the rest at price 0, so their subtotals add up to that of the invoice.
            if sum(map(_subtotal, parts)) != _subtotal(before[name]):
                return f"{name}: the subtotals of its classes alone do not add up to its subtotal"
            for k, (tax_class, part) in enumerate(zip(used, parts)):
                tax, topped = dict(part["taxes"])[tax_class], tax_class == lift and part["top_up"] > 0
                # Kind 3, no effect. Tax is worked out per class: the lines of other classes don't count for it.
                if not topped and not (tax_class == lift and before[name]["top_up"] > 0):
                    if tax != dict(before[name]["taxes"])[tax_class]:
                        return f"{name}: the tax of {tax_class} changes with the lines of other classes"
                twin = after.get(f"{fresh}{n}t{k}")
                if twin:
                    # Kind 3, no effect. Line amounts and minimum charge don't depend on the tax class.
                    if (twin["net"], twin["top_up"]) != (part["net"], part["top_up"]):
                        return f"{name}: net or top-up changes with the tax class"
                    # Kind 3 and 2, conserved. Tax: at a rate and at the rest of 100 % the two taxes share out the taxable
                    # amount; of two exact halves both go away from zero, which makes one cent more.
                    amount = _subtotal(part)
                    if amount * data["tax_rates"][tax_class] % 10000 == 5000:
                        amount += 1 if amount > 0 else -1
                    if not topped and tax + dict(twin["taxes"])[fresh + tax_class] != amount:
                        return f"{name}: the taxes on {tax_class} at a rate and at the rest of 100 % don't share out the amount"

        count = range(len(invoice["lines"]))
        if f"{fresh}{n}l0" in after:
            alone = [_subtotal(after[f"{fresh}{n}l{k}"]) for k in count]
            # Kind 3 and 2, conserved. Rounding is per line and the subtotal is a sum over lines: the copies have one line
            # each at its price and the others at price 0.
            if sum(alone) != _subtotal(before[name]):
                return f"{name}: the subtotals of its lines alone do not add up to its subtotal"
            share = own[invoice["customer"]]
            if share:
                for k in count:
                    left, rest = _subtotal(after[f"{fresh}{n}z{k}"]), _subtotal(after[f"{fresh}{n}r{k}"])
                    # Kind 3 and 2, conserved. Customer discount: it is taken of what the volume discount left. At a discount
                    # and at the rest of 100 % the two amounts share out what is paid without one. Halves go to the even
                    # cent, so only an odd amount split into exact halves can be a cent off.
                    off = 1 if left % 2 and left * share % 10000 == 5000 else 0
                    if abs(alone[k] + rest - left) > off:
                        return f"{name}: line {k} at a discount and at the rest of 100 % don't share out the amount"

        whole, split = after.get(f"{fresh}{n}g"), after.get(f"{fresh}{n}h")
        if whole:
            # Kind 3, no effect. Credit lines get no volume discount and this customer has none, so a credit line may be split
            # into two of the same product, price and class. Tax is rounded once per class.
            if any(whole[key] != split[key] for key in ("top_up", "net", "taxes", "total")):
                return f"{name}: taken back as a whole, splitting a line changes the amounts"
    return None


def _other_minimum(data, changed, invoice, old, new):
    lift = data["minimum"]["tax_class"]
    # Kind 3, no effect. Minimum charge: an invoice that has only credit lines gets no top-up, whatever the minimum is.
    if all(line["quantity"] < 0 for line in invoice["lines"]):
        return None if new == old else "only credit lines, but it changes with the minimum or with other invoices"
    # Kind 3, no effect. Line amounts don't depend on the minimum or on other invoices.
    if _subtotal(new) != _subtotal(old):
        return "the subtotal changes with the minimum or with other invoices"
    # Kind 3, no effect. The top-up counts only for the tax of its own class.
    taxes, new_taxes = dict(old["taxes"]), dict(new["taxes"])
    if any(new_taxes[name] != tax for name, tax in taxes.items() if name != lift):
        return "a tax of another class changes with the minimum or with other invoices"
    step = changed["minimum"]["amount"] - data["minimum"]["amount"]
    if step < 0:
        old, new, taxes, new_taxes, step = new, old, new_taxes, taxes, -step
    # From here on `new` is the one with the higher minimum.
    if old["top_up"] == 0:
        # Kind 3, bound. Minimum charge: not below the lower minimum, so at most the step below the higher one.
        return None if new["top_up"] <= step else "the top-up grows by more than the minimum"
    # Kind 3, shift. Minimum charge: the top-up is the difference to the minimum, so it grows by the same step.
    if new["top_up"] - old["top_up"] != step:
        return "the top-up does not grow with the minimum"
    # Kind 3, shift. Tax: the top-up is taxed in its class. The step is a multiple of 10000, so the tax grows by a whole number
    # of cents; only from a negative to a positive amount can the halves make a difference.
    grown = new_taxes[lift] - taxes[lift] - step // 10000 * data["tax_rates"][lift]
    credit = any(line["quantity"] < 0 and line["tax_class"] == lift for line in invoice["lines"])
    if abs(grown) > (1 if credit else 0):
        return "the tax does not grow with the top-up"
    return None


def _sold_without_customer_discount(data):
    free = {customer["id"] for customer in data["customers"] if customer["discount"] == 0}
    return (invoice for invoice in data["invoices"] if invoice["customer"] in free
            and any(line["quantity"] > 0 and line["unit_price"] for line in invoice["lines"]))


def _other_share(data):
    """Kind 3. Every tier gives the rest of 100 % instead of its discount."""
    changed = deepcopy(data)
    for tier in changed["tiers"]:
        tier["discount"] = 10000 - tier["discount"]
    return changed


def _compare_other_share(data, before, after):
    for invoice in _sold_without_customer_discount(data):
        # Kind 3 and 2, conserved. Volume discount: without a customer discount, the amounts a line leaves at a discount and at
        # the rest of 100 % share out its gross amount. Credit lines get no volume discount, so they count in full both
        # times. Halves go to the even cent, so only an odd amount split into exact halves can be a cent off.
        returned, sold = _span(invoice["lines"])
        off = sum(1 for line in invoice["lines"] if line["quantity"] > 0 and any(
            line["quantity"] * line["unit_price"] % 2 and line["quantity"] * line["unit_price"] * tier["discount"] % 10000 == 5000
            for tier in data["tiers"]))
        name = invoice["id"]
        if abs(_subtotal(before[name]) + _subtotal(after[name]) - sold - 2 * returned) > off:
            return f"{name}: at the tiers' discounts and at the rest of 100 %, the subtotals don't share out the gross amounts"
    return None
