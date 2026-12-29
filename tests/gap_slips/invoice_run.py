"""Made-up programs with the slip of the gap in invoice_run: the reference, with a rate that becomes a float before it is multiplied."""
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from math import floor

from convgate.task import TASKS, load_module


def _solve(name, **changes):
    """The reference with some of its rounding functions replaced."""
    module = load_module(TASKS / "invoice_run" / "check.py")
    vars(module).update(changes)

    def solve(data):
        return module.reference(data)

    solve.__name__ = name
    return solve


def _away(value):
    return floor(abs(value) + 0.5) * (1 if value >= 0 else -1)


SLIPS = {"inexact_halves": [
    _solve("discounts_float_factor", _half_even=lambda amount, rate: round(amount * (rate / 10000))),
    _solve("discounts_decimal_of_float",
           _half_even=lambda amount, rate: int((amount * Decimal(rate / 10000)).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))),
    _solve("tax_float_factor", _half_away=lambda amount, rate: _away(amount * (rate / 10000))),
    _solve("tax_decimal_of_float",
           _half_away=lambda amount, rate: int((amount * Decimal(rate / 10000)).quantize(Decimal(1), rounding=ROUND_HALF_UP))),
]}
