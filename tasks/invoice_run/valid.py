"""Which inputs spec.md allows."""
import re
from datetime import date


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    """Each check may rely on the ones before it, as only the first problem is asked for."""
    if not _has_keys(data, "customers", "tiers", "tax_rates", "minimum", "invoices"):
        yield "the input needs exactly the keys customers, tiers, tax_rates, minimum and invoices"
    customers, tiers, rates = data["customers"], data["tiers"], data["tax_rates"]
    minimum, invoices = data["minimum"], data["invoices"]

    if not _is_list(customers, 0, 20):
        yield "customers is not a list of at most 20"
    for n, customer in enumerate(customers):
        if not _has_keys(customer, "id", "discount"):
            yield f"customer {n} needs exactly the keys id and discount"
        if not _is_name(customer["id"]):
            yield f"the id of customer {n} is not made of a to z and digits"
        if not _is_int(customer["discount"], 0, 10000):
            yield f"the discount of customer {n} is not an integer from 0 to 10000"
    ids = {customer["id"] for customer in customers}
    if len(ids) < len(customers):
        yield "a customer is listed twice"

    if not _is_list(tiers, 1, 6):
        yield "tiers is not a list of 1 to 6"
    for n, tier in enumerate(tiers):
        if not _has_keys(tier, "up_to", "discount"):
            yield f"tier {n} needs exactly the keys up_to and discount"
        if not _is_int(tier["discount"], 0, 10000):
            yield f"the discount of tier {n} is not an integer from 0 to 10000"
    *bounds, last = [tier["up_to"] for tier in tiers]
    if last is not None:
        yield "up_to of the last tier is not null"
    if not all(_is_int(bound, 1, 10000) for bound in bounds):
        yield "up_to of a tier before the last is not an integer from 1 to 10000"
    if any(low >= high for low, high in zip(bounds, bounds[1:])):
        yield "up_to does not increase from tier to tier"

    if type(rates) is not dict or not 1 <= len(rates) <= 6:
        yield "tax_rates is not an object with 1 to 6 classes"
    for name, rate in rates.items():
        if not _is_name(name):
            yield f"tax class {name!r} is not made of a to z and digits"
        if not _is_int(rate, 0, 10000):
            yield f"the rate of tax class {name} is not an integer from 0 to 10000"

    if not _has_keys(minimum, "amount", "tax_class"):
        yield "minimum needs exactly the keys amount and tax_class"
    if not _is_int(minimum["amount"], 0, 1000000):
        yield "minimum.amount is not an integer from 0 to 1000000"
    if type(minimum["tax_class"]) is not str or minimum["tax_class"] not in rates:
        yield "minimum.tax_class is not in tax_rates"

    if not _is_list(invoices, 0, 40):
        yield "invoices is not a list of at most 40"
    for n, invoice in enumerate(invoices):
        if not _has_keys(invoice, "id", "customer", "issued", "lines"):
            yield f"invoice {n} needs exactly the keys id, customer, issued and lines"
        if not _is_name(invoice["id"]):
            yield f"the id of invoice {n} is not made of a to z and digits"
        if type(invoice["customer"]) is not str or invoice["customer"] not in ids:
            yield f"the customer of invoice {n} is not in customers"
        if not _is_date(invoice["issued"]):
            yield f"issued of invoice {n} is not a date in the years 2000 to 2099"
        if not _is_list(invoice["lines"], 1, 12):
            yield f"lines of invoice {n} is not a list of 1 to 12"
        for line in invoice["lines"]:
            if not _has_keys(line, "product", "quantity", "unit_price", "tax_class"):
                yield f"a line of invoice {n} needs exactly the keys product, quantity, unit_price and tax_class"
            if not _is_name(line["product"]):
                yield f"a product on invoice {n} is not made of a to z and digits"
            if not _is_int(line["quantity"], -10000, 10000) or line["quantity"] == 0:
                yield f"a quantity on invoice {n} is 0 or not an integer from -10000 to 10000"
            if not _is_int(line["unit_price"], 0, 1000000):
                yield f"a unit_price on invoice {n} is not an integer from 0 to 1000000"
            if type(line["tax_class"]) is not str or line["tax_class"] not in rates:
                yield f"a tax class on invoice {n} is not in tax_rates"
    if len({invoice["id"] for invoice in invoices}) < len(invoices):
        yield "an invoice id is used twice"


def _has_keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _is_list(value, low, high):
    return type(value) is list and low <= len(value) <= high


def _is_int(value, low, high):
    return type(value) is int and low <= value <= high


def _is_name(value):
    return type(value) is str and re.fullmatch("[a-z0-9]+", value) is not None


def _is_date(text):
    if type(text) is not str or not re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}", text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True
