"""Goes scale by scale and uses whole numbers only: all scores of a scale are put over one common denominator."""

from bisect import bisect_left
from math import gcd, lcm


def lowest_terms(numerator, denominator):
    divisor = gcd(numerator, denominator)
    return [numerator // divisor, denominator // divisor]


def choose_sheets(sheets, is_valid):
    """The positions of the sheets that are used, in order."""
    chosen = {}
    for position, sheet in enumerate(sheets):
        count = len([a for a in sheet["answers"] if is_valid(a)])
        best = chosen.get(sheet["person"])
        if best is None or count >= best[0]:
            chosen[sheet["person"]] = (count, position)
    return sorted(position for _, position in chosen.values())


def solve(data):
    possible = range(data["lowest"], data["highest"] + 1)
    ends = data["lowest"] + data["highest"]

    def is_valid(answer):
        return answer is not None and answer in possible

    sheets = [data["sheets"][position] for position in choose_sheets(data["sheets"], is_valid)]
    people = []
    for sheet in sheets:
        valid = [a for a in sheet["answers"] if is_valid(a)]
        flat = len(valid) >= data["flat_from"] and min(valid) == max(valid)
        people.append({"person": sheet["person"], "flat": flat, "scores": []})

    names = list(dict.fromkeys(item["scale"] for item in data["items"]))
    scales = []
    for name in names:
        columns = [(i, item["reversed"]) for i, item in enumerate(data["items"]) if item["scale"] == name]
        ratios = []  # exact scores as (numerator, denominator) of the people who count
        for sheet, person in zip(sheets, people):
            total = answered = 0
            for column, turned in columns:
                answer = sheet["answers"][column]
                if is_valid(answer):
                    answered += 1
                    total += ends - answer if turned else answer
            if answered == 0 or len(columns) - answered > data["max_missing"]:
                person["scores"].append(None)
                continue
            numerator = total * len(columns)
            shown = (2 * numerator + answered) // (2 * answered)
            person["scores"].append({"score": shown, "band": bisect_left(data["cuts"], shown)})
            if not person["flat"]:
                ratios.append((numerator, answered))

        n = len(ratios)
        common = lcm(*(denominator for _, denominator in ratios))
        values = [numerator * (common // denominator) for numerator, denominator in ratios]
        total = sum(values)
        squares = sum(value * value for value in values)
        scales.append(
            {
                "scale": name,
                "n": n,
                "mean": lowest_terms(total, n * common) if n else None,
                "variance": lowest_terms(n * squares - total * total, n * (n - 1) * common**2) if n > 1 else None,
            }
        )
    return {"people": people, "scales": scales}
