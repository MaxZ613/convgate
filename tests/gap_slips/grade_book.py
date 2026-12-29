"""Results at a limit, halves of a tenth and equal shares that floats miss. Everything else stays exact."""
from pathlib import Path

CHECK = Path(__file__).parents[2] / "tasks" / "grade_book" / "check.py"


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


FLOATS = """

def _total(floats, way, whole=100):
    weights = sum(weight for weight, _ in floats)
    if way == "share":  # 0 to 1, turned into percent at the end
        return sum(weight * share for weight, share in floats) / weights * whole
    if way == "percent":  # percent from the start
        return sum(weight * (share * 100) for weight, share in floats) / weights
    return sum(weight / weights * (share * 100) for weight, share in floats)


def _tenths_of(floats, way):
    if not floats:
        return None
    if way == "text":
        return int(Decimal(str(_total(floats, "percent"))).quantize(Decimal("0.1"), ROUND_HALF_UP) * 10)
    return floor(_total(floats, "share", 1000) + 0.5) if way == "share" else floor(_total(floats, "percent") * 10 + 0.5)


def _late_share(data, assignment, mark, points, way):
    if mark is None:
        return 0.0
    days = max(0, (date.fromisoformat(mark["submitted"]) - date.fromisoformat(assignment["due"])).days)
    given, top, percent = mark["points"], assignment["max"], data["late_percent"]
    if way == "percent_first":
        return (given - min(days * (percent / 100) * top, given / 2)) / top
    if way == "max_first":
        return (given - min(top * percent / 100 * days, given / 2)) / top
    return given / top - min(days * percent / 100, given / top / 2)  # shares from the start


from decimal import ROUND_HALF_UP, Decimal
"""
KEEP_FLOATS = [("rows, weighted, weights, steps = [], 0, 0, 0", "rows, weighted, weights, steps, floats = [], 0, 0, 0, []"),
               ('weights += category["weight"]', 'weights += category["weight"]\n            floats.append((category["weight"], float(result)))')]


def _minimum(name, below):
    return _slip(name, ('result * 100 < category["minimum"]', below))


def _limit(name, way):
    return _slip(name, *KEEP_FLOATS, ('row["from"] <= total * 100', f'row["from"] <= _total(floats, "{way}")'), extra=FLOATS)


def _half(name, way):
    return _slip(name, *KEEP_FLOATS, ('"result": _tenths(result)', f'"result": _tenths_of(result is not None and [(1, float(result))], "{way}")'),
                 ('"total": _tenths(total)', f'"total": _tenths_of(floats, "{way}")'),
                 extra="\nfrom math import floor\n" + FLOATS)


def _tie(name, way):
    return _slip(name, ('regular.append((points / assignment["max"],',
                        'regular.append((_late_share(data, assignment, marks.get((student, assignment["id"])), points, '
                        f'"{way}"),'), extra=FLOATS)


SLIPS = {
    "exact_limit": [
        _minimum("minimum_by_share_times_100", 'float(result) * 100 < category["minimum"]'),
        _limit("total_of_shares", "share"),
        _limit("total_of_percents", "percent"),
        _limit("total_by_parts_of_the_weight", "parts"),
    ],
    "exact_half": [
        _half("share_times_1000", "share"),
        _half("percent_times_10", "percent"),
        _half("decimal_from_the_text_of_a_float", "text"),
    ],
    "late_tie": [
        _tie("percent_turned_into_a_part_first", "percent_first"),
        _tie("deduction_per_day_first", "max_first"),
        _tie("deducted_from_the_share", "shares"),
    ],
}
