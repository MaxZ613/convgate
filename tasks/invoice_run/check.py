"""The reference answer, and the check the graders use. The answer is unique, so the check compares."""


def _half_even(amount, rate):
    """amount * rate / 10000 as a whole number, halves to even."""
    whole, rest = divmod(amount * rate, 10000)
    return whole + (rest > 5000 or rest == 5000 and whole % 2 == 1)


def _half_away(amount, rate):
    size = (abs(amount * rate) + 5000) // 10000
    return size if amount >= 0 else -size


def _tier_discount(tiers, volume):
    return next(tier["discount"] for tier in tiers if tier["up_to"] is None or volume <= tier["up_to"])


def _invoice(data, invoice, customer_discount):
    lines, minimum = invoice["lines"], data["minimum"]
    volumes = {}
    for line in lines:
        if line["quantity"] > 0:
            volumes[line["product"]] = volumes.get(line["product"], 0) + line["quantity"]

    taxable = {}
    for line in lines:
        gross = line["quantity"] * line["unit_price"]
        rate = _tier_discount(data["tiers"], volumes[line["product"]]) if line["quantity"] > 0 else 0
        left = gross - _half_even(gross, rate)
        net = left - _half_even(left, customer_discount)
        taxable[line["tax_class"]] = taxable.get(line["tax_class"], 0) + net

    subtotal, top_up = sum(taxable.values()), 0
    if subtotal < minimum["amount"] and volumes:
        top_up = minimum["amount"] - subtotal
        taxable[minimum["tax_class"]] = taxable.get(minimum["tax_class"], 0) + top_up

    taxes = [[name, _half_away(amount, data["tax_rates"][name])] for name, amount in sorted(taxable.items())]
    net = subtotal + top_up
    return {"id": invoice["id"], "top_up": top_up, "net": net, "taxes": taxes, "total": net + sum(t for _, t in taxes)}


def reference(data):
    answer = []
    for customer in data["customers"]:
        own = [invoice for invoice in data["invoices"] if invoice["customer"] == customer["id"]]
        own.sort(key=lambda invoice: invoice["issued"], reverse=True)  # equal dates keep their order
        answer += [_invoice(data, invoice, customer["discount"]) for invoice in own]
    return answer


def _same(got, want):
    """Equal, with equal types: neither 1.0 nor true is 1."""
    if type(got) is not type(want):
        return False
    if type(want) is dict:
        return got.keys() == want.keys() and all(_same(got[key], want[key]) for key in want)
    if type(want) is list:
        return len(got) == len(want) and all(map(_same, got, want))
    return got == want


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not list or len(output) != len(expected):
        return f"not a list of {len(expected)} invoices"
    for i, (got, want) in enumerate(zip(output, expected)):
        if type(got) is not dict or got.keys() != want.keys():
            return f"invoice {i}: not an object with the keys {', '.join(want)}"
        for key in want:
            if not _same(got[key], want[key]):
                return f"invoice {i}: wrong {key}, should be {want[key]}"
    return None
