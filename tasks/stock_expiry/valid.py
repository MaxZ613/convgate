"""What spec.md promises about the input."""
import re
from datetime import date


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    if not _keys(data, "batches", "orders", "count_on", "warn_days"):
        yield "the input does not have exactly the four keys"
    if not _day(data["count_on"]):
        yield "count_on is not a day from 2000 to 2099"
    if not _whole(data["warn_days"], 0, 1000):
        yield "warn_days is not a whole number from 0 to 1,000"
    for name in ("batches", "orders"):
        if type(data[name]) is not list or len(data[name]) > 100:
            yield f"{name} is not a list of at most 100"
    for batch in data["batches"]:
        yield from _batch_problems(batch)
    ids = [batch["id"] for batch in data["batches"]]
    if len(set(ids)) < len(ids):
        yield "two batches have the same id"
    for order in data["orders"]:
        if not _keys(order, "product", "date", "units", "min_days"):
            yield "an order does not have exactly the four keys"
        if not _name(order["product"]):
            yield "the product of an order is not 1 to 20 characters from a-z, 0-9 and -"
        if not _day(order["date"]):
            yield "the date of an order is not a day from 2000 to 2099"
        if not _whole(order["units"], 1, 10_000):
            yield "the units of an order are not a whole number from 1 to 10,000"
        if not _whole(order["min_days"], 0, 1000):
            yield "min_days is not a whole number from 0 to 1,000"


def _batch_problems(batch):
    if not _keys(batch, "id", "product", "received", "units", "expires", "held_from", "held_until"):
        yield "a batch does not have exactly the seven keys"
    if not _name(batch["id"]) or not _name(batch["product"]):
        yield "the id or product of a batch is not 1 to 20 characters from a-z, 0-9 and -"
    if not _day(batch["received"]):
        yield "received is not a day from 2000 to 2099"
    if not _whole(batch["units"], 1, 10_000):
        yield "the units of a batch are not a whole number from 1 to 10,000"
    if batch["expires"] is not None and not _day(batch["expires"]) and not _month(batch["expires"]):
        yield "expires is neither a day or month from 2000 to 2099 nor null"
    held_from, held_until = batch["held_from"], batch["held_until"]
    if held_from is not None and not _day(held_from) or held_until is not None and not _day(held_until):
        yield "held_from or held_until is neither a day from 2000 to 2099 nor null"
    if held_from is None and held_until is not None:
        yield "a batch without a hold has a day of release"
    if held_until is not None and held_until <= held_from:
        yield "a hold does not end after its first day"


def _keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _whole(value, low, high):
    return type(value) is int and low <= value <= high


def _name(text):
    return type(text) is str and re.fullmatch("[a-z0-9-]{1,20}", text) is not None


def _month(text):
    return type(text) is str and re.fullmatch("20[0-9]{2}-(0[1-9]|1[0-2])", text) is not None


def _day(text):
    if type(text) is not str or not re.fullmatch("20[0-9]{2}-[0-9]{2}-[0-9]{2}", text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True
