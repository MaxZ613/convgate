"""A first rating below 0 that is rounded towards 0 instead of down."""
from pathlib import Path

CHECK = Path(__file__).parents[2] / "tasks" / "rating_update" / "check.py"


def _slip(name, *changes):
    """The reference of check.py with a few pieces of its text replaced."""
    source = CHECK.read_text(encoding="utf-8")
    for old, new in changes:
        assert source.count(old) == 1, f"{name}: {old}"
        source = source.replace(old, new)
    module = {"__name__": name}
    exec(compile(source, name, "exec"), module)
    module["reference"].__name__ = name
    return module["reference"]


AVERAGE = "sum(worth) // len(worth)"

SLIPS = {"first_below_zero": [
    _slip("int_of_the_quotient", (AVERAGE, "int(sum(worth) / len(worth))")),
    _slip("whole_numbers_with_the_sign_apart", (AVERAGE, "abs(sum(worth)) // len(worth) * (1 if sum(worth) > 0 else -1)")),
    _slip("nearest_whole_number", (AVERAGE, "round(sum(worth) / len(worth))")),
]}
