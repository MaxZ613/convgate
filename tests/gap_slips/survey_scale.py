"""Scores on an exact half that floats put a point too low. The statistics stay exact."""
from pathlib import Path

CHECK = Path(__file__).parents[2] / "tasks" / "survey_scale" / "check.py"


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


SHOWN = "floor(exact + Fraction(1, 2))"
FLOATS = """

def _shown(data, scale, valid, way):
    items = [(i, item["reversed"]) for i, item in enumerate(data["items"]) if item["scale"] == scale]
    known = [data["lowest"] + data["highest"] - valid[i] if turned else valid[i] for i, turned in items if i in valid]
    mean, missing = sum(known) / len(known), len(items) - len(known)
    score = mean * len(items) if way == "mean" else len(items) / len(known) * sum(known) if way == "scale" else sum(known)
    if way == "loop":
        for _ in range(missing):
            score += mean
    return floor(score + 0.5)
"""


def _float(name, way):
    return _slip(name, (SHOWN, f"_shown(data, scale, valid, '{way}')"), extra=FLOATS)


SLIPS = {"half_score": [
    _float("mean_times_items", "mean"),
    _float("sum_scaled_up_to_all_items", "scale"),
    _float("mean_added_in_a_loop", "loop"),
]}
