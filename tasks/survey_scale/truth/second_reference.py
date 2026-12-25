"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Whole numbers only: a score is kept as a multiple of one small unit, and the variance comes from the differences
between all pairs of people instead of from the mean.
"""
import json
from math import gcd, lcm

UNIT = lcm(*range(1, 41))  # every exact score is a whole number of 1/UNIT, as a scale has at most 40 items


def _lowest_terms(top, bottom):
    shared = gcd(top, bottom)
    return [top // shared, bottom // shared]


def _table(data, sheet):
    """One entry per item: (scale, answer as given, item score), or (scale, None, None) if it is missing."""
    possible = range(data["lowest"], data["highest"] + 1)
    for item, answer in zip(data["items"], sheet["answers"]):
        if answer in possible:
            yield item["scale"], answer, possible[-1 - possible.index(answer)] if item["reversed"] else answer
        else:
            yield item["scale"], None, None


def _is_used(tables, sheets, i):
    """Does no other sheet of the same person beat sheet i?"""
    def rank(j):
        return sum(answer is not None for _, answer, _ in tables[j]), j

    return all(rank(j) <= rank(i) for j, other in enumerate(sheets) if other["person"] == sheets[i]["person"])


def _units(table, scale, max_missing):
    """The exact score in units of 1/UNIT, or None."""
    column = [score for name, _, score in table if name == scale]
    known = [score for score in column if score is not None]
    if column.count(None) > max_missing or not known:
        return None
    fill = sum(known) * UNIT // len(known)
    return sum(fill if score is None else score * UNIT for score in column)


def _shown(units, cuts):
    score = (2 * units + UNIT) // (2 * UNIT)
    return {"score": score, "band": len([cut for cut in cuts if score > cut])}


def reference(data):
    sheets = data["sheets"]
    tables = [list(_table(data, sheet)) for sheet in sheets]
    used = [i for i in range(len(sheets)) if _is_used(tables, sheets, i)]
    names = [item["scale"] for item in data["items"]]
    scales = sorted(set(names), key=names.index)

    def flat(i):
        given = [answer for _, answer, _ in tables[i] if answer is not None]
        return len(given) >= data["flat_from"] and min(given) == max(given)

    units = {(i, scale): _units(tables[i], scale, data["max_missing"]) for i in used for scale in scales}

    def summary(scale):
        values = [units[i, scale] for i in used if not flat(i) and units[i, scale] is not None]
        n = len(values)
        pairs = sum((a - b) ** 2 for k, a in enumerate(values) for b in values[:k])
        return {
            "scale": scale,
            "n": n,
            "mean": _lowest_terms(sum(values), n * UNIT) if n else None,
            "variance": _lowest_terms(pairs, n * (n - 1) * UNIT**2) if n > 1 else None,
        }

    return {
        "people": [{
            "person": sheets[i]["person"],
            "flat": flat(i),
            "scores": [None if units[i, s] is None else _shown(units[i, s], data["cuts"]) for s in scales],
        } for i in used],
        "scales": [summary(scale) for scale in scales],
    }


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"
