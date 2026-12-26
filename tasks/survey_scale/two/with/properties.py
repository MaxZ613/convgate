"""Properties of a right answer. Kinds: 1 a fact about the output, 2 a conserved total, 3 the effect of a known change."""
import copy
from fractions import Fraction
from math import floor, gcd

LETTERS = "abcdefghijklmnopqrstuvwxyz"


def check(data, output):
    # Kind 1. Output: exactly the keys shown, whole numbers, fractions in lowest terms with a positive denominator.
    if why := _shape(output):
        return why
    people, scales = output["people"], output["scales"]

    # Kind 1. Output: one entry per scale, in the order in which the scales first appear in `items`.
    names = _scales(data)
    if [row["scale"] for row in scales] != names:
        return "the scales are not those of the items, in the order of their first item"
    # Kind 1. Output: one entry per person who has a sheet, one score or null per scale.
    persons = [entry["person"] for entry in people]
    if len(set(persons)) != len(persons) or set(persons) != {sheet["person"] for sheet in data["sheets"]}:
        return "people does not have each person of the sheets once"
    if any(len(entry["scores"]) != len(names) for entry in people):
        return "a person does not have one score per scale"

    # Kind 1. Output: people are in the order of their used sheets, so whoever has all sheets before another's comes first.
    first, last = {}, {}
    for place, sheet in enumerate(data["sheets"]):
        first.setdefault(sheet["person"], place)
        last[sheet["person"]] = place
    latest = -1
    for person in persons:
        if last[person] < latest:
            return f"{person} comes after somebody whose sheets all come later"
        latest = max(latest, first[person])

    seen = {}
    for k, row in enumerate(scales):
        size = sum(item["scale"] == row["scale"] for item in data["items"])
        low, high = size * data["lowest"], size * data["highest"]
        shown = [(entry["flat"], entry["scores"][k]) for entry in people if entry["scores"][k]]
        for _, score in shown:
            # Kind 1. Scores: every item score, replaced ones too, lies between lowest and highest.
            if not low <= score["score"] <= high:
                return "a score is outside the range of its scale"
            # Kind 1. Scores: a band is a number of cuts.
            if not 0 <= score["band"] <= len(data["cuts"]):
                return "a band is not from 0 to the number of cuts"
            if seen.setdefault(score["score"], score["band"]) != score["band"]:
                return "equal scores have different bands"
        counted = [score["score"] for flat, score in shown if not flat]
        n = row["n"]
        # Kind 2. Statistics: n counts the people who have a score and are not flat.
        if n != len(counted):
            return "n is not the number of people with a score who are not flat"
        # Kind 1. Output: mean is null if n is 0, variance is null if n is 0 or 1, and only then.
        if (row["mean"] is None) != (n == 0) or (row["variance"] is None) != (n < 2):
            return "mean or variance is null at the wrong n"
        if n and not low <= Fraction(*row["mean"]) <= high:  # Kind 1. As for the scores.
            return "a mean is outside the range of its scale"
        # Kind 2. Statistics: n times the mean is the total of the exact scores, and rounding moves each by at most a half.
        if n > 1 and abs(sum(counted) - n * Fraction(*row["mean"])) > Fraction(n, 2):
            return "the mean does not fit the total of the scores"
        # Kind 1. Statistics: a sum of squares is not negative.
        if n > 1 and row["variance"][0] < 0:
            return "a variance is negative"
    # Kind 1. Scores: a higher score has no fewer cuts below it.
    bands = [band for _, band in sorted(seen.items())]
    if bands != sorted(bands):
        return "a higher score has a lower band"
    return None


def _shape(output):
    if not _keys(output, "people", "scales") or type(output["people"]) is not list or type(output["scales"]) is not list:
        return "the output is not an object with the lists people and scales"
    for entry in output["people"]:
        if not _keys(entry, "person", "flat", "scores") or type(entry["person"]) is not str:
            return "an entry of people has the wrong keys or no name"
        if type(entry["flat"]) is not bool or type(entry["scores"]) is not list:
            return "flat is not true or false, or scores is not a list"
        for score in entry["scores"]:
            if score is not None and not (_keys(score, "score", "band") and all(type(v) is int for v in score.values())):
                return "a score is neither null nor two whole numbers"
    for row in output["scales"]:
        if not _keys(row, "scale", "n", "mean", "variance") or type(row["n"]) is not int:
            return "an entry of scales has the wrong keys or n is not a whole number"
        for pair in (row["mean"], row["variance"]):
            if pair is None:
                continue
            if type(pair) is not list or len(pair) != 2 or any(type(v) is not int for v in pair):
                return "a fraction is not a list of two whole numbers"
            if pair[1] < 1 or gcd(*pair) != 1:
                return "a fraction is not in lowest terms with a positive denominator"
    return None


def _keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _scales(data):
    return list(dict.fromkeys(item["scale"] for item in data["items"]))


def _is_valid(data, answer):
    return answer is not None and data["lowest"] <= answer <= data["highest"]


def _missing(rng, low, high):
    """Some way to write a missing answer when the range is low to high."""
    return rng.choice([None, 99, high + 1, max(low - 1, 0) if low else high + 1])


def _new_names(data, rng, count):
    taken, names = {sheet["person"] for sheet in data["sheets"]}, []
    while len(names) < count:
        name = "".join(rng.choice(LETTERS) for _ in range(6))
        if name not in taken:
            taken.add(name)
            names.append(name)
    return names


def changes(data, rng):
    rest = [_unanswered(data, rng), _turned(data, rng), _repeated(data, rng), _moved(data, rng)]
    rng.shuffle(rest)
    return [change for change in [_added(data, rng), *rest] if change]


def _added(data, rng):
    """More sheets that are not used, a person without a valid answer, a person with a flat sheet, and more cuts."""
    new = copy.deepcopy(data)
    low, high, count = data["lowest"], data["highest"], len(data["items"])
    sheets = new["sheets"]
    originals = [sheet for sheet in sheets if any(_is_valid(data, answer) for answer in sheet["answers"])]
    rng.shuffle(originals)

    def other(sheet, fewer):
        valid = sum(_is_valid(data, answer) for answer in sheet["answers"]) - fewer
        kept = set(rng.sample(range(count), valid))
        codes = rng.random() < 0.5
        return {"person": sheet["person"], "answers": [
            rng.randint(low, high) if i in kept else 99 if codes else _missing(rng, low, high) for i in range(count)]}

    empty, flat = _new_names(data, rng, 2)
    if len(sheets) < 100:
        answers = [_missing(rng, low, high) for _ in range(count)]
        sheets.insert(rng.randint(0, len(sheets)), {"person": empty, "answers": answers})
    if len(sheets) < 100 and data["flat_from"] <= count:
        sheets.insert(rng.randint(0, len(sheets)), {"person": flat, "answers": [rng.randint(low, high)] * count})
    for sheet in originals[:6]:
        if len(sheets) < 100:  # as many valid answers, but before the other sheet
            place = next(i for i, old in enumerate(sheets) if old is sheet)
            sheets.insert(rng.randint(0, place), other(sheet, 0))
        if len(sheets) < 100:  # fewer valid answers, anywhere
            sheets.insert(rng.choice([len(sheets), rng.randint(0, len(sheets))]), other(sheet, 1))

    scale = rng.choice(_scales(data))
    size = sum(item["scale"] == scale for item in data["items"])
    free = [cut for cut in range(size * low, size * high + 1) if cut not in data["cuts"]]
    new["cuts"] = sorted(data["cuts"] + rng.sample(free, min(len(free), 10 - len(data["cuts"]))))
    return ("added", new) if new != data else None


def _unanswered(data, rng):
    """The same number of new items in every scale, which nobody has answered; the limit rises by that number."""
    names = _scales(data)
    room = (40 - len(data["items"])) // len(names)
    if not room:
        return None
    more = rng.randint(1, min(room, 3))
    new = copy.deepcopy(data)
    added = [{"scale": name, "reversed": rng.random() < 0.5} for name in names for _ in range(more)]
    rng.shuffle(added)
    new["items"] += added
    for sheet in new["sheets"]:
        sheet["answers"] += [_missing(rng, data["lowest"], data["highest"]) for _ in added]
    new["max_missing"] = min(40, data["max_missing"] + more)
    return "unanswered", new


def _turned(data, rng):
    """`reversed` is the other way round for all items of some scales."""
    names = _scales(data)
    chosen = set(rng.sample(names, rng.randint(1, max(1, len(names) - 1))))
    new = copy.deepcopy(data)
    for item in new["items"]:
        if item["scale"] in chosen:
            item["reversed"] = not item["reversed"]
    return "turned", new


def _repeated(data, rng):
    """The questionnaire several times over, limits to match, and every sheet once more under a new name."""
    count, flat_from = len(data["items"]), data["flat_from"]
    fitting = [k for k in (2, 3, 4) if k * count <= 40 and k * flat_from - (k - 1) <= 40]
    times = rng.choice(fitting) if fitting else 1
    twice = 0 < len(data["sheets"]) <= 50
    if times == 1 and not twice:
        return None
    new = copy.deepcopy(data)
    new["items"] = [dict(item) for _ in range(times) for item in data["items"]]
    for sheet in new["sheets"]:
        sheet["answers"] = sheet["answers"] * times
    new["max_missing"] = min(40, times * data["max_missing"] + times - 1)
    new["flat_from"] = times * flat_from - (times - 1)
    if twice:
        persons = list(dict.fromkeys(sheet["person"] for sheet in data["sheets"]))
        renamed = dict(zip(persons, _new_names(data, rng, len(persons))))
        new["sheets"] += [{"person": renamed[sheet["person"]], "answers": list(sheet["answers"])} for sheet in new["sheets"]]
    return "repeated", new


def _moved(data, rng):
    """All valid answers move by the same number, and the range with them; it may also get wider."""
    low, high = data["lowest"], data["highest"]
    options = [(by, below, above) for by in range(-2, 3) for below in range(3) for above in range(3)
               if (by or below or above) and 0 <= low + by - below <= 9 and high + by + above <= 10]
    if not options:
        return None
    even = [option for option in options if option[1] == option[2]]
    by, below, above = rng.choice(even if even and rng.random() < 0.6 else options)
    new = copy.deepcopy(data)
    new["lowest"], new["highest"] = low + by - below, high + by + above
    for sheet in new["sheets"]:
        sheet["answers"] = [answer + by if _is_valid(data, answer) else _missing(rng, new["lowest"], new["highest"])
                            for answer in sheet["answers"]]
    return f"moved {by}", new


def compare(name, data, output, changed, changed_output):
    old, new = output["people"], changed_output["people"]
    rows = list(zip(output["scales"], changed_output["scales"]))
    if name == "added":
        return _compare_added(data, output, changed, changed_output)

    if name == "repeated" and len(changed["sheets"]) > len(data["sheets"]):
        # Kind 3. One sheet per person: the copied sheets give the same people once more, under their new names.
        renamed = {a["person"]: b["person"] for a, b in zip(data["sheets"], changed["sheets"][len(data["sheets"]):])}
        old = old + [{**entry, "person": renamed[entry["person"]]} for entry in old]
    # Kind 3. One sheet per person, flat sheets: these changes leave the used sheets, their order and flat as they are.
    if [(entry["person"], entry["flat"]) for entry in old] != [(entry["person"], entry["flat"]) for entry in new]:
        return f"{name}: the people, their order or flat changed"
    # Kind 3. Scores: they also leave as they are who has a score.
    if any((a is None) != (b is None) for p, q in zip(old, new) for a, b in zip(p["scores"], q["scores"])):
        return f"{name}: somebody got or lost a score"

    scores = [[(p["scores"][k], q["scores"][k]) for p, q in zip(old, new) if p["scores"][k]] for k in range(len(rows))]
    rule = {"unanswered": _unanswered_scale, "turned": _turned_scale, "repeated": _repeated_scale}.get(name, _moved_scale)
    for (before, after), pairs in zip(rows, scores):
        items = [item for item in data["items"] if item["scale"] == before["scale"]]
        if why := rule(name, data, changed, items, before, after, pairs):
            return f"{name}: {why}"
    return None


def _compare_added(data, output, changed, changed_output):
    known = {sheet["person"] for sheet in data["sheets"]}
    old, new = output["people"], [entry for entry in changed_output["people"] if entry["person"] in known]
    # Kind 3. One sheet per person: a sheet with fewer valid answers, or as many but earlier, is not used.
    if [(entry["person"], entry["flat"]) for entry in old] != [(entry["person"], entry["flat"]) for entry in new]:
        return "added: sheets that are not used changed the people, their order or flat"
    extra = [cut for cut in changed["cuts"] if cut not in data["cuts"]]
    for a, b in ((a, b) for p, q in zip(old, new) for a, b in zip(p["scores"], q["scores"])):
        if (a is None) != (b is None) or a and a["score"] != b["score"]:
            return "added: sheets that are not used changed a score"
        # Kind 3. Scores: a new cut raises the band of the scores it lies below by one, and no other band.
        if a and b["band"] - a["band"] != sum(cut < a["score"] for cut in extra):
            return "added: the new cuts did not raise the bands of just the scores above them"
    for entry in changed_output["people"]:
        if entry["person"] in known:
            continue
        sheet = next(sheet for sheet in changed["sheets"] if sheet["person"] == entry["person"])
        if any(_is_valid(data, answer) for answer in sheet["answers"]):
            # Kind 3. Flat sheets: the new person with one answer everywhere is flat and gets scores like everyone else.
            if not entry["flat"] or None in entry["scores"]:
                return "added: the new person with a flat sheet is not flat or lacks a score"
        # Kind 3. Scores, flat sheets: the new person without a valid answer has no score and is not flat.
        elif entry["flat"] or any(entry["scores"]):
            return "added: the new person without a valid answer is flat or has a score"
    # Kind 3. Flat sheets, statistics: neither new person counts, and sheets that are not used don't either.
    if output["scales"] != changed_output["scales"]:
        return "added: people or sheets that don't count changed the statistics"
    return None


def _statistics(before, after, factor=1, plus=0, people=1):
    """Whether n, mean and variance are those of the old exact scores times `factor` plus `plus`, each `people` times."""
    n = before["n"]
    if after["n"] != people * n:
        return "n is not what the change makes it"
    if n and Fraction(*after["mean"]) != factor * Fraction(*before["mean"]) + plus:
        return "the mean did not follow the change"
    if people * n > 1:
        squares = (n - 1) * Fraction(*before["variance"]) if n > 1 else 0
        if (people * n - 1) * Fraction(*after["variance"]) != people * factor ** 2 * squares:
            return "the variance did not follow the change"
    return None


def _stretched(pairs, factor):
    """Whether each new score can be the old exact score times `factor`: rounding leaves some room around both."""
    half = Fraction(1, 2)
    if any(not floor(factor * (a["score"] - half) + half) <= b["score"] <= floor(factor * (a["score"] + half) + half)
           for a, b in pairs):
        return "a score did not grow with its scale"
    return None


def _unanswered_scale(name, data, changed, items, before, after, pairs):
    # Kind 3. Scores: a missing answer counts as the mean of the valid ones, so exact scores grow like the number of items.
    # Statistics: the mean grows by the same factor and the variance by its square.
    more = (len(changed["items"]) - len(data["items"])) // len(_scales(data))
    factor = Fraction(len(items) + more, len(items))
    return _stretched(pairs, factor) or _statistics(before, after, factor)


def _repeated_scale(name, data, changed, items, before, after, pairs):
    # Kind 3. Scores: with every item there several times, exact scores are that many times as high.
    # Statistics: with everybody there twice, n and the sum of the squared differences double; the divisor is n - 1.
    times = len(changed["items"]) // len(data["items"])
    people = 2 if len(changed["sheets"]) > len(data["sheets"]) else 1
    return _stretched(pairs, times) or _statistics(before, after, times, 0, people)


def _turned_scale(name, data, changed, items, before, after, pairs):
    flags = [item["reversed"] for item in changed["items"] if item["scale"] == before["scale"]]
    if flags == [item["reversed"] for item in items]:
        # Kind 3. Scores: a scale depends on its own items only.
        return None if before == after and all(a == b for a, b in pairs) else "a scale that was left alone changed"
    # Kind 3. Answers: an item score and its reversed one add up to lowest + highest, so the exact scores add up to that
    # for every item. Scores: an exact half is rounded up both times, which gives one more.
    total = len(items) * (data["lowest"] + data["highest"])
    if any(a["score"] + b["score"] - total not in (0, 1) for a, b in pairs):
        return "a score and its reversed one do not add up"
    return _statistics(before, after, -1, total)


def _moved_scale(name, data, changed, items, before, after, pairs):
    # Kind 3. Answers: an item score moves with the answer, that of a reversed item with lowest + highest less the answer.
    by = int(name.split()[1])
    turned = changed["lowest"] + changed["highest"] - data["lowest"] - data["highest"] - by
    moves = {len(items) * (turned if item["reversed"] else by) for item in items}
    low, high = min(moves), max(moves)
    if any(not low <= b["score"] - a["score"] <= high for a, b in pairs):
        return "a score did not move with the answers"
    if low == high:
        if low == 0 and any(a != b for a, b in pairs):
            return "a band changed though the scores are the same"
        return _statistics(before, after, 1, low)
    if before["n"] != after["n"]:
        return "n changed"
    if before["n"] and not low <= Fraction(*after["mean"]) - Fraction(*before["mean"]) <= high:
        return "a mean did not move with the answers"
    return None
