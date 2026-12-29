"""Run times a minute too long, because a float lands just above a whole number of minutes."""
from pathlib import Path

CHECK = Path(__file__).parents[2] / "tasks" / "irrigation_plan" / "check.py"


def _slip(name, *changes, extra=""):
    """The reference of check.py with a few pieces of its text replaced. `extra` is code for its end."""
    source = CHECK.read_text(encoding="utf-8")
    for old, new in changes:
        assert source.count(old) == 1, f"{name}: {old}"
        source = source.replace(old, new)
    module = {"__name__": name}
    exec(compile(source + extra, name, "exec"), module)
    module["reference"].__name__ = name
    return module["reference"]


MINUTES = '(zone["minutes"] * data["percent"] + 99) // 100'


def _ceil(name, product):
    return _slip(name, (MINUTES, f"ceil({product})"), extra="\nfrom math import ceil\n")


SLIPS = {"whole_minutes": [
    _ceil("factor_first", 'zone["minutes"] * (data["percent"] / 100)'),
    _ceil("minutes_first", 'zone["minutes"] / 100 * data["percent"]'),
    _ceil("percent_times_a_hundredth", 'zone["minutes"] * (data["percent"] * 0.01)'),
]}
