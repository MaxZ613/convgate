"""Follows the text literally: marks missing answers, fills them in with the mean, adds up, then compares all pairs."""

from collections import Counter
from fractions import Fraction
from itertools import combinations


class Sheet:
    def __init__(self, raw, data):
        self.person = raw["person"]
        self.answers = {}
        for index, answer in enumerate(raw["answers"]):
            if answer is not None and data["lowest"] <= answer <= data["highest"]:
                self.answers[index] = answer
        self.data = data

    def is_flat(self):
        tally = Counter(self.answers.values())
        return len(tally) == 1 and tally.total() >= self.data["flat_from"]

    def item_score(self, index):
        answer = self.answers.get(index)
        if answer is not None and self.data["items"][index]["reversed"]:
            return self.data["lowest"] + self.data["highest"] - answer
        return answer

    def exact_score(self, scale):
        row = [self.item_score(i) for i, item in enumerate(self.data["items"]) if item["scale"] == scale]
        known = [score for score in row if score is not None]
        if not known or row.count(None) > self.data["max_missing"]:
            return None
        mean = Fraction(sum(known), len(known))
        return sum((mean if score is None else Fraction(score) for score in row), Fraction(0))


def shown(exact, cuts):
    if exact is None:
        return None
    whole, rest = divmod(exact, 1)
    score = whole + 1 if rest * 2 >= 1 else whole
    band = 0
    for cut in cuts:
        if cut < score:
            band += 1
    return {"score": score, "band": band}


def as_pair(fraction):
    return [fraction.numerator, fraction.denominator]


def statistics_of(scale, values):
    n = len(values)
    result = {"scale": scale, "n": n, "mean": None, "variance": None}
    if n > 0:
        result["mean"] = as_pair(sum(values, Fraction(0)) / n)
    if n > 1:
        # The squared differences of all pairs add up to n times those from the mean.
        tally = Counter(values)
        pairs = combinations(tally.items(), 2)
        spread = sum(((x - y) ** 2 * times_x * times_y for (x, times_x), (y, times_y) in pairs), Fraction(0))
        result["variance"] = as_pair(spread / (n * (n - 1)))
    return result


def solve(data):
    scales = []
    for item in data["items"]:
        if item["scale"] not in scales:
            scales.append(item["scale"])

    # From the last sheet to the first, so that an earlier sheet has to be strictly better.
    best = {}
    for position in reversed(range(len(data["sheets"]))):
        sheet = Sheet(data["sheets"][position], data)
        rival = best.get(sheet.person)
        if rival is None or len(sheet.answers) > len(rival[1].answers):
            best[sheet.person] = (position, sheet)
    sheets = [sheet for _, sheet in sorted(best.values(), key=lambda entry: entry[0])]

    table = [[sheet.exact_score(scale) for scale in scales] for sheet in sheets]
    flat = [sheet.is_flat() for sheet in sheets]
    people = [
        {"person": sheet.person, "flat": is_flat, "scores": [shown(exact, data["cuts"]) for exact in row]}
        for sheet, is_flat, row in zip(sheets, flat, table)
    ]
    counted = [row for row, is_flat in zip(table, flat) if not is_flat]
    return {
        "people": people,
        "scales": [
            statistics_of(scale, [row[i] for row in counted if row[i] is not None]) for i, scale in enumerate(scales)
        ],
    }
