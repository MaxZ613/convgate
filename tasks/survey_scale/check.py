"""The reference answer, and the check the graders use. Every input has exactly one answer."""
from fractions import Fraction
from math import floor


def _valid(data, sheet):
    """{item number: answer} without the missing ones."""
    return {i: answer for i, answer in enumerate(sheet["answers"])
            if answer is not None and data["lowest"] <= answer <= data["highest"]}


def _used(data):
    """Each person's one sheet, as (person, valid answers), in the order of the sheets."""
    best = {}
    for place, sheet in enumerate(data["sheets"]):
        valid = _valid(data, sheet)
        rival = best.get(sheet["person"])
        if rival is None or len(valid) >= len(rival[1]):
            best[sheet["person"]] = (place, valid)
    return [(person, valid) for person, (_, valid) in sorted(best.items(), key=lambda pair: pair[1][0])]


def _exact(data, scale, valid):
    """The exact score on one scale, or None."""
    items = [i for i, item in enumerate(data["items"]) if item["scale"] == scale]
    scores = []
    for i in items:
        if i in valid:
            turned = data["items"][i]["reversed"]
            scores.append(data["lowest"] + data["highest"] - valid[i] if turned else valid[i])
    if not scores or len(items) - len(scores) > data["max_missing"]:
        return None
    return Fraction(sum(scores), len(scores)) * len(items)


def _pair(number):
    return [number.numerator, number.denominator]


def reference(data):
    scales = list(dict.fromkeys(item["scale"] for item in data["items"]))
    people, counted = [], [[] for _ in scales]
    for person, valid in _used(data):
        flat = len(valid) >= data["flat_from"] and len(set(valid.values())) == 1
        scores = []
        for k, scale in enumerate(scales):
            exact = _exact(data, scale, valid)
            if exact is None:
                scores.append(None)
                continue
            shown = floor(exact + Fraction(1, 2))
            scores.append({"score": shown, "band": sum(cut < shown for cut in data["cuts"])})
            if not flat:
                counted[k].append(exact)
        people.append({"person": person, "flat": flat, "scores": scores})

    rows = []
    for scale, values in zip(scales, counted):
        n = len(values)
        mean = Fraction(sum(values), n) if n else None
        variance = sum((value - mean) ** 2 for value in values) / Fraction(n - 1) if n > 1 else None
        rows.append({"scale": scale, "n": n, "mean": None if mean is None else _pair(mean),
                     "variance": None if variance is None else _pair(variance)})
    return {"people": people, "scales": rows}


def _difference(got, want, where):
    """Where two JSON values differ, or None. Types count, so 1, 1.0 and true all differ."""
    if type(got) is not type(want):
        return f"{where} is not {want}"[:200]
    if type(want) is dict:
        if got.keys() != want.keys():
            return f"{where} does not have the right keys"
        return next((why for key in want if (why := _difference(got[key], want[key], f"{where} {key}"))), None)
    if type(want) is list:
        if len(got) != len(want):
            return f"{where} does not have {len(want)} entries"
        return next((why for i, pair in enumerate(zip(got, want)) if (why := _difference(*pair, f"{where} {i}"))), None)
    return None if got == want else f"{where} is not {want}"


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    return _difference(output, reference(data), "output")
