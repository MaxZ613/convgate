"""Wrong: a missing answer is replaced by the person's mean over all scales."""
from bisect import bisect_left
from fractions import Fraction
from math import floor


def solve(data):
    low, high = data["lowest"], data["highest"]
    scales, size = [], {}
    for item in data["items"]:
        name = item["scale"]
        if name not in size:
            scales.append(name)
            size[name] = 0
        size[name] += 1

    chosen = {}
    for sheet in data["sheets"]:
        total, answered = dict.fromkeys(scales, 0), dict.fromkeys(scales, 0)
        given = []
        for item, answer in zip(data["items"], sheet["answers"]):
            if answer is None or answer < low or answer > high:
                continue
            given.append(answer)
            answered[item["scale"]] += 1
            total[item["scale"]] += low + high - answer if item["reversed"] else answer
        old = chosen.get(sheet["person"])
        if old and len(old[0]) > len(given):
            continue
        chosen.pop(sheet["person"], None)  # so that the person moves to the place of this sheet
        chosen[sheet["person"]] = (given, total, answered)

    stats = {name: [0, Fraction(0), Fraction(0)] for name in scales}
    people = []
    for person, (given, total, answered) in chosen.items():
        flat = len(given) >= data["flat_from"] and given.count(given[0]) == len(given)
        average = Fraction(sum(total.values()), len(given)) if given else None
        scores = []
        for name in scales:
            known = answered[name]
            if known == 0 or size[name] - known > data["max_missing"]:
                scores.append(None)
                continue
            exact = total[name] + (size[name] - known) * average
            shown = floor(exact + Fraction(1, 2))
            scores.append({"score": shown, "band": bisect_left(data["cuts"], shown)})
            if not flat:
                stats[name][0] += 1
                stats[name][1] += exact
                stats[name][2] += exact * exact
        people.append({"person": person, "flat": flat, "scores": scores})

    rows = []
    for name in scales:
        n, sum1, sum2 = stats[name]
        mean = list((sum1 / n).as_integer_ratio()) if n else None
        variance = list(((sum2 - sum1 * sum1 / n) / (n - 1)).as_integer_ratio()) if n > 1 else None
        rows.append({"scale": name, "n": n, "mean": mean, "variance": variance})
    return {"people": people, "scales": rows}
