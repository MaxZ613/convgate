"""Fractions for the exact scores, and mean and variance from the statistics module."""

import statistics
from fractions import Fraction
from math import floor


def solve(data):
    low, high = data["lowest"], data["highest"]
    scales = {}
    for index, item in enumerate(data["items"]):
        scales.setdefault(item["scale"], []).append(index)

    # The sheet used for each person, as (number of valid answers, position); the largest pair wins.
    used = {}
    for position, sheet in enumerate(data["sheets"]):
        valid = sum(1 for answer in sheet["answers"] if answer is not None and low <= answer <= high)
        used[sheet["person"]] = max(used.get(sheet["person"], (-1, -1)), (valid, position))

    people = []
    samples = {scale: [] for scale in scales}
    for valid, position in sorted(used.values(), key=lambda pair: pair[1]):
        sheet = data["sheets"][position]
        answers = [a if a is not None and low <= a <= high else None for a in sheet["answers"]]
        flat = valid >= data["flat_from"] and len(set(answers) - {None}) == 1
        scores = []
        for scale, indexes in scales.items():
            points = [
                low + high - answers[i] if data["items"][i]["reversed"] else answers[i]
                for i in indexes
                if answers[i] is not None
            ]
            if not points or len(indexes) - len(points) > data["max_missing"]:
                scores.append(None)
                continue
            exact = Fraction(sum(points) * len(indexes), len(points))
            shown = floor(exact + Fraction(1, 2))
            scores.append({"score": shown, "band": sum(cut < shown for cut in data["cuts"])})
            if not flat:
                samples[scale].append(exact)
        people.append({"person": sheet["person"], "flat": flat, "scores": scores})

    summary = []
    for scale, sample in samples.items():
        mean = variance = None
        if sample:
            mean = list(Fraction(statistics.mean(sample)).as_integer_ratio())
        if len(sample) > 1:
            variance = list(Fraction(statistics.variance(sample)).as_integer_ratio())
        summary.append({"scale": scale, "n": len(sample), "mean": mean, "variance": variance})
    return {"people": people, "scales": summary}
