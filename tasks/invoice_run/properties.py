"""What must hold for any right invoice run. No property works out an amount of an invoice of `data` from its lines."""
import copy
import json


def volumes(invoice):
    found = {}
    for line in invoice["lines"]:
        if line["quantity"] > 0:
            found[line["product"]] = found.get(line["product"], 0) + line["quantity"]
    return found


def tier_index(tiers, volume):
    return next(i for i, tier in enumerate(tiers) if tier["up_to"] is None or volume <= tier["up_to"])


def only_credit(invoice):
    return all(line["quantity"] < 0 for line in invoice["lines"])


def subtotal(entry):
    return entry["net"] - entry["top_up"]


def check(data, output):
    # Kind 1, shape: one object per invoice, with exactly the keys shown and whole numbers.
    if type(output) is not list or any(set(e) != {"id", "top_up", "net", "taxes", "total"} for e in output):
        return "the output does not have the right form"
    invoices = {invoice["id"]: (n, invoice) for n, invoice in enumerate(data["invoices"])}
    if sorted(entry["id"] for entry in output) != sorted(invoices):
        return "the output does not have each invoice once"
    # Kind 1, order: "grouped by customer, in the order of `customers`", "newest first", same day in the order of the input.
    place = {customer["id"]: n for n, customer in enumerate(data["customers"])}
    listed = [invoices[entry["id"]] for entry in output]
    for (n, one), (m, two) in zip(listed, listed[1:]):
        if place[one["customer"]] > place[two["customer"]]:
            return "the customers are not in the order of `customers`"
        if one["customer"] == two["customer"]:
            if one["issued"] < two["issued"]:
                return "an older invoice comes before a newer one"
            if one["issued"] == two["issued"] and n > m:
                return "invoices of one day are not in the order of the input"
    for entry, (_, invoice) in zip(output, listed):
        names = [name for name, _ in entry["taxes"]]
        numbers = [entry["top_up"], entry["net"], entry["total"], *(tax for _, tax in entry["taxes"])]
        if any(type(number) is not int for number in numbers):
            return "an amount is not a whole number"
        # Kind 1, names and order: classes that occur, each once, in alphabetical order ("Output", `taxes`).
        if names != sorted(set(names)):
            return "the tax classes are not in alphabetical order, each once"
        own, extra = {line["tax_class"] for line in invoice["lines"]}, set()
        if entry["top_up"] > 0:
            extra = {data["minimum"]["tax_class"]}
        if not own | extra <= set(names):
            return "a tax class of the invoice is missing"
        if not set(names) <= own | extra:
            return "a tax class is listed that the invoice does not have"
        # Kind 2: "`total` is `net` plus all the taxes".
        if entry["total"] != entry["net"] + sum(tax for _, tax in entry["taxes"]):
            return "the total is not the net amount plus the taxes"
        # Kind 1, bounds: a top-up only adds, and it lifts an invoice with a line that is no credit line to the minimum.
        if entry["top_up"] < 0:
            return "a top-up is negative"
        if not only_credit(invoice) and entry["net"] < data["minimum"]["amount"]:
            return "an invoice stays below the minimum"
        # Kind 1, bounds: no discount is above 100 %, so a net amount lies between 0 and the gross amount of its line.
        gross = [line["quantity"] * line["unit_price"] for line in invoice["lines"]]
        if not sum(g for g in gross if g < 0) <= subtotal(entry) <= sum(g for g in gross if g > 0):
            return "the subtotal is outside the gross amounts"
    return None


def changes(data, rng):
    made = [higher_minimum(data, rng)]
    added = new_invoices(data, rng)
    if added:
        made.append(added)
    kind = rng.choice([None, None, free_customer, free_goods])
    made.append(kind(data, rng) if kind else ("no effect", no_effect(data, rng)))
    return made


def no_effect(data, rng):
    """Another order where order says nothing, tiers changed where no volume lies, and lines and entries that add nothing."""
    new = copy.deepcopy(data)
    present = {volume for invoice in data["invoices"] for volume in volumes(invoice).values()}
    tiers = new["tiers"]
    used = {tier_index(tiers, volume) for volume in present}
    for i, tier in enumerate(tiers):
        if i not in used:
            tier["discount"] = rng.choice([d for d in (0, 1000, 6000, 10000) if d != tier["discount"]])
    # A limit moves up to just before the next volume that occurs, or down to the last one
    for i, tier in enumerate(tiers[:-1]):
        above = tiers[i + 1]["up_to"] or 10001
        room = [bound for bound in range(tier["up_to"] + 1, min(above, tier["up_to"] + 30))
                if not any(tier["up_to"] < volume <= bound for volume in present)]
        if room and rng.random() < 0.7:
            tier["up_to"] = rng.choice(room)
    # A tier cut in two with the same discount
    if len(tiers) < 6 and rng.random() < 0.5:
        i = rng.randrange(len(tiers))
        low, high = tiers[i - 1]["up_to"] if i else 0, tiers[i]["up_to"] or 10000
        if high - low > 1:
            tiers.insert(i, {"up_to": rng.randrange(low + 1, min(high, low + 12)), "discount": tiers[i]["discount"]})

    for invoice in new["invoices"]:
        if len(invoice["lines"]) < 12 and rng.random() < 0.6:  # takes back goods that cost nothing: no volume, no amount
            line = rng.choice(invoice["lines"])
            invoice["lines"].append({**line, "quantity": -rng.randrange(1, 30), "unit_price": 0})
        rng.shuffle(invoice["lines"])
    # Invoices of one customer and day keep their order, all others may move
    order = {}
    for invoice in new["invoices"]:
        order.setdefault((invoice["customer"], invoice["issued"]), []).append(invoice)
    slots = [key for key, group in order.items() for _ in group]
    rng.shuffle(slots)
    new["invoices"] = [order[key].pop(0) for key in slots]
    if len(new["customers"]) < 20:
        new["customers"].append({"id": "nobody", "discount": 777})
    rng.shuffle(new["customers"])
    rates = list(new["tax_rates"].items())
    if len(rates) < 6:
        rates.append(("0unused", 1234))
    rng.shuffle(rates)
    new["tax_rates"] = dict(rates)
    return new


def new_invoices(data, rng):
    """Invoices added: mirrors of others, single credit lines whose discount or tax is an exact half, and volumes at the end or
    the beginning of a tier. The name of the change says what was chosen: {id: ["mirror", id]}, {id: ["line", net, tax or null]}
    and {id: ["tier", subtotal]}."""
    new, chosen = copy.deepcopy(data), {}
    room = 40 - len(data["invoices"])
    plain = [invoice for invoice in data["invoices"] if not only_credit(invoice) and all(
        data["tiers"][tier_index(data["tiers"], volume)]["discount"] == 0 for volume in volumes(invoice).values())
        and all(line["quantity"] > 0 for line in invoice["lines"])]
    for n, invoice in enumerate(plain[:room - 8]):
        mirror = copy.deepcopy(invoice)
        mirror["id"] = f"mirror{n}"
        for line in mirror["lines"]:
            line["quantity"] *= -1
        new["invoices"].insert(rng.randrange(len(new["invoices"]) + 1), mirror)
        chosen[mirror["id"]] = ["mirror", invoice["id"]]
    if len(data["customers"]) <= 17 and room >= 8:
        new["customers"].append({"id": "newfull", "discount": 0})
        halves = [(name, rate, k) for name, rate in data["tax_rates"].items() for k in range(12)
                  if rate and (10000 * k + 5000) % rate == 0]
        for n, (name, rate, k) in enumerate(rng.sample(halves, min(2, len(halves)))):
            price = (10000 * k + 5000) // rate  # its tax is exactly k and a half
            line = {"product": "new", "quantity": -1, "unit_price": price, "tax_class": name}
            new["invoices"].append({"id": f"tax{n}", "customer": "newfull", "issued": "2050-01-01", "lines": [line]})
            chosen[f"tax{n}"] = ["line", -price, -(k + 1)]
        volumes_there = [(tier["up_to"], i) for i, tier in enumerate(data["tiers"][:-1])]
        volumes_there += [(bound + 1, i + 1) for bound, i in volumes_there]
        for n, (volume, i) in enumerate(rng.sample(volumes_there, min(2, len(volumes_there)))):
            # At a price of 10000 a tier takes off its discount in cents for each unit, whichever line it is on
            part = rng.randrange(volume)
            name = rng.choice(list(data["tax_rates"]))
            lines = [{"product": "new", "quantity": quantity, "unit_price": price, "tax_class": name}
                     for quantity, price in ((part, 10000), (volume - part, 10000), (-1, 0)) if quantity]
            new["invoices"].append({"id": f"tier{n}", "customer": "newfull", "issued": "2050-01-02", "lines": lines})
            chosen[f"tier{n}"] = ["tier", volume * (10000 - data["tiers"][i]["discount"])]
        new["customers"].insert(0, {"id": "newhalf", "discount": 5000})
        for n in range(2):
            even = rng.randrange(0, 40, 2)
            price = 2 * even + (1 if n else -1)  # half of it is half a cent above, or below, the even number
            if price > 0:
                line = {"product": "new", "quantity": -1, "unit_price": price, "tax_class": rng.choice(list(data["tax_rates"]))}
                new["invoices"].append({"id": f"half{n}", "customer": "newhalf", "issued": "2050-01-01", "lines": [line]})
                chosen[f"half{n}"] = ["line", even - price, None]
    return ("new invoices " + json.dumps(chosen), new) if chosen else None


def higher_minimum(data, rng):
    """10000 cents more, so that the tax of a top-up grows by exactly the rate."""
    new = copy.deepcopy(data)
    new["minimum"]["amount"] += 10000
    return "higher minimum", new


def free_customer(data, rng):
    new = copy.deepcopy(data)
    buyers = sorted({invoice["customer"] for invoice in data["invoices"]})
    lucky = rng.choice(buyers) if buyers else None
    for customer in new["customers"]:
        if customer["id"] == lucky:
            customer["discount"] = 10000
    return f"free customer {lucky}", new


def free_goods(data, rng):
    new = copy.deepcopy(data)
    for tier in new["tiers"]:
        tier["discount"] = 10000
    return "free goods", new


def compare(name, data, output, changed, changed_output):
    old, now = {e["id"]: e for e in output}, {e["id"]: e for e in changed_output}
    invoices = {invoice["id"]: invoice for invoice in data["invoices"]}
    # Kind 3, no effect: a tier says nothing about volumes outside it, up_to is the last volume of its tier ("up to and
    # including"), credit lines are left out of the volume, and orders of lines, customers and classes say nothing about
    # amounts. Where the invoices stand is left to `check`.
    if name == "no effect":
        return None if old == now else "an invoice changes though nothing that concerns it has changed"

    # Kind 3, items added: an invoice does not touch the others. The mirror of an invoice without volume discount and
    # top-up is its negative ("The customer's own discount applies to every line, credit lines included", both roundings
    # treat plus and minus alike, "only credit lines gets no top-up"). A half cent of discount "goes to the even cent", a
    # half cent of tax "goes away from zero, for negative amounts as well". A tier reaches "up to and including its own `up_to`",
    # and its discount holds for the "whole gross amount" of each line.
    if name.startswith("new invoices "):
        for key, entry in old.items():
            if now[key] != entry:
                return "an added invoice changes another one"
        for key, (kind, *what) in json.loads(name.removeprefix("new invoices ")).items():
            entry = now[key]
            if kind == "mirror":
                other = old[what[0]]
                if other["top_up"] == 0 and (entry["top_up"], entry["net"], entry["taxes"]) != (
                        0, -other["net"], [[c, -tax] for c, tax in other["taxes"]]):
                    return "an invoice that takes back all goods of another one is not its negative"
            elif kind == "tier":
                if subtotal(entry) != what[0]:
                    return "a volume at the edge of a tier does not get the tier's discount on all units"
            elif entry["net"] != what[0]:
                return "an exact half cent of discount does not go to the even cent, or a credit line gets a top-up"
            elif what[1] is not None and entry["taxes"][0][1] != what[1]:
                return "an exact half cent of tax does not go away from zero"
        return None

    # Kind 3, a shift: a minimum that is 10000 higher lifts every top-up by 10000 and its tax by the rate, creates top-ups up to
    # that size, and leaves subtotals, other taxes and invoices with only credit lines alone.
    if name == "higher minimum":
        special, rate = data["minimum"]["tax_class"], data["tax_rates"][data["minimum"]["tax_class"]]
        for key, was in old.items():
            entry = now[key]
            if only_credit(invoices[key]):
                if entry != was:
                    return "the minimum changes an invoice that has only credit lines"
                continue
            if subtotal(entry) != subtotal(was):
                return "the minimum changes a subtotal"
            grown = entry["top_up"] - was["top_up"]
            if not 0 <= grown <= 10000 or was["top_up"] and grown != 10000:
                return "a top-up does not grow with the minimum"
            before, after = dict(was["taxes"]), dict(entry["taxes"])
            if any(after[c] != tax for c, tax in before.items() if c != special):
                return "the minimum changes the tax of another class"
            if grown == 10000:
                more = after[special] - before.get(special, 0)
                # Exact, but for the direction of a half where the amount passes 0
                if abs(more - rate) > (before.get(special, 0) <= 0 and special in before):
                    return "the tax does not grow by the rate for 10000 cents more"
        return None

    # Kind 3: a customer discount of 100 % takes all that "is left of the line's gross amount after the volume discount",
    # so the customer's subtotals become 0. Other customers' invoices stay.
    if name.startswith("free customer "):
        lucky = name.removeprefix("free customer ")
        for key, entry in now.items():
            if invoices[key]["customer"] != lucky:
                if entry != old[key]:
                    return "a customer's discount changes another customer's invoice"
            elif subtotal(entry) != 0:
                return "a customer discount of 100 % leaves something of the subtotal"
        return None

    # Kind 3: with 100 % in every tier only credit lines are left, and "Credit lines get no volume discount".
    for key, entry in now.items():
        if only_credit(invoices[key]) and entry != old[key]:
            return "the volume discount changes an invoice that has only credit lines"
        if subtotal(entry) > 0 or (subtotal(entry) != 0 and all(l["quantity"] > 0 for l in invoices[key]["lines"])):
            return "a volume discount of 100 % leaves something of a line"
    return None
