"""Properties of survey_scale. Each has its kind (1 a fact, 2 a total, 3 a known effect of a change) and its rule of the spec."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from math import ceil, floor, gcd, lcm

HALF = Fraction(1, 2)
LETTERS = "abcdefghijklmnopqrstuvwxyz"


# ---------------------------------------------------------------- one output

def check(data, output):
    return next(_wrong(data, output), None)


def _wrong(data, output):
    # Kind 1, "Output": exactly the keys shown, numbers are integers.
    if not _keys(output, "people", "scales") or type(output["people"]) is not list or type(output["scales"]) is not list:
        yield "the output is not an object with the lists people and scales"
    people, rows = output["people"], output["scales"]
    if not all(_keys(p, "person", "flat", "scores") and type(p["flat"]) is bool and type(p["scores"]) is list for p in people):
        yield "an entry of people does not have the right shape"
    if not all(_keys(row, "scale", "n", "mean", "variance") and type(row["n"]) is int for row in rows):
        yield "an entry of scales does not have the right shape"
    for person in people:
        if len(person["scores"]) != len(rows):
            yield "a person does not have one score per scale"
        if not all(s is None or _keys(s, "score", "band") and type(s["score"]) is type(s["band"]) is int
                   for s in person["scores"]):
            yield "a score does not have the right shape"

    # Kind 1, "Output": one entry per scale, in the order in which they first appear in items.
    names, sizes = [row["scale"] for row in rows], Counter(item["scale"] for item in data["items"])
    if len(set(names)) != len(names) or set(names) != set(sizes):
        yield "scales does not have one entry per scale"
    first = [next(i for i, item in enumerate(data["items"]) if item["scale"] == name) for name in names]
    if first != sorted(first):
        yield "the scales are not in the order in which they first appear"

    # Kind 1, "Output": one entry per person, in an order in which sheets of theirs stand in sheets.
    persons = [person["person"] for person in people]
    if len(set(persons)) != len(persons) or set(persons) != {sheet["person"] for sheet in data["sheets"]}:
        yield "people does not have one entry per person"
    rest = iter([sheet["person"] for sheet in data["sheets"]])
    if not all(person in rest for person in persons):
        yield "no choice of sheets gives this order of people"

    # Kind 1, "Flat sheets": a flat sheet has at least flat_from valid answers (a bound only: it does not say who is flat).
    most = _most_valid(data)
    if any(person["flat"] and most[person["person"]] < data["flat_from"] for person in people):
        yield "a person is flat with fewer than flat_from valid answers"

    bands = {}
    for k, row in enumerate(rows):
        size, n = sizes[row["scale"]], row["n"]
        low, high = size * data["lowest"], size * data["highest"]
        shown = [person["scores"][k]["score"] for person in people if person["scores"][k]]
        # Kind 1, "Answers" and "Scores": every item score lies from lowest to highest.
        if not all(low <= score <= high for score in shown):
            yield "a score is outside the range of its scale"
        for person in people:
            if person["scores"][k]:
                bands.setdefault(person["scores"][k]["score"], set()).add(person["scores"][k]["band"])

        # Kind 2, "Statistics": the people with a score who are not flat add up to n.
        counted = [person["scores"][k]["score"] for person in people if person["scores"][k] and not person["flat"]]
        if n != len(counted):
            yield "n is not the number of people with a score who are not flat"
        # Kind 1, "Output": mean is null if n is 0, variance if n is 0 or 1.
        if (row["mean"] is None) != (n == 0) or (row["variance"] is None) != (n < 2):
            yield "mean or variance is null at the wrong n"
        # Kind 1, "Statistics": lowest terms and a positive denominator.
        if not all(value is None or _fraction(value) for value in (row["mean"], row["variance"])):
            yield "mean or variance is not a fraction in lowest terms"
        if n == 0:
            continue
        mean = Fraction(*row["mean"])
        # Kind 1, "Statistics": the mean of numbers within a range lies in that range.
        if not low <= mean <= high:
            yield "a mean is outside the range of its scale"
        # Kind 2, "Scores" and "Statistics": the shown scores add up to n times the mean, but for the rounding,
        # which takes off less than a half and adds at most a half per person.
        if not -HALF * n < sum(counted) - n * mean <= HALF * n:
            yield "the scores shown and the mean do not add up"
        # Kind 1, "Scores" and "Statistics": the exact scores are whole numbers over a number of valid answers, which
        # limits the denominators.
        step = lcm(*range(max(1, size - data["max_missing"]), size))
        if (mean * n * step).denominator != 1:
            yield "a mean has a denominator that no answers give"
        if n > 1:
            variance = Fraction(*row["variance"])
            if (variance * n * (n - 1) * step ** 2).denominator != 1:
                yield "a variance has a denominator that no answers give"
            # Kind 1, "Statistics": squares are not negative, and n numbers within a range spread only so far.
            if not 0 <= variance * (n - 1) <= n * Fraction(high - low, 2) ** 2:
                yield "a variance is out of bounds"

    # Kind 1, "Scores": the band is a number of cuts, depends on the score shown only and does not fall when that rises; the
    # cuts are different whole numbers from 0.
    if any(len(found) > 1 for found in bands.values()):
        yield "the same score has two bands"
    ladder = [(score, *found) for score, found in sorted(bands.items())]
    if not all(0 <= band <= min(score, len(data["cuts"])) for score, band in ladder):
        yield "a band is out of bounds"
    if not all(0 <= b[1] - a[1] <= b[0] - a[0] for a, b in zip(ladder, ladder[1:])):
        yield "the bands do not rise with the scores"


def _keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _fraction(value):
    return (type(value) is list and len(value) == 2 and all(type(part) is int for part in value)
            and value[1] > 0 and gcd(*value) == 1)


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    made = [("additions", _additions(data, rng)), ("shift and copies", _shift(data, rng)),
            ("turned items", _turn(data, rng)), ("empty items", _empty_items(data, rng))]
    return [(name, changed) for name, changed in made if changed is not None]


def _is_valid(data, answer):
    return answer is not None and data["lowest"] <= answer <= data["highest"]


def _count(data, sheet):
    return sum(_is_valid(data, answer) for answer in sheet["answers"])


def _most_valid(data):
    most = {}
    for sheet in data["sheets"]:
        most[sheet["person"]] = max(most.get(sheet["person"], 0), _count(data, sheet))
    return most


def _missing(data, rng):
    codes = [None, 99, data["highest"] + 1]
    if data["lowest"]:
        codes += [0, data["lowest"] - 1]
    return rng.choice(codes)


def _new_name(taken, rng):
    while True:
        name = "".join(rng.choice(LETTERS) for _ in range(rng.randint(3, 6)))
        if name not in taken:
            taken.add(name)
            return name


def _additions(data, rng):
    """Sheets that are not used, other marks for missing, limits moved where nobody is, more cuts, a flat and an empty sheet."""
    new = deepcopy(data)
    sheets, items = new["sheets"], new["items"]
    for sheet in sheets:
        sheet["answers"] = [a if _is_valid(data, a) else _missing(data, rng) for a in sheet["answers"]]
    _move_limits(new, rng)
    for _ in range(min(3, 98 - len(sheets)) if sheets else 0):
        _add_unused(new, rng)
    if rng.random() < 0.5:
        order = rng.sample(range(len(items)), len(items))
        new["items"] = items = [items[i] for i in order]
        for sheet in sheets:
            sheet["answers"] = [sheet["answers"][i] for i in order]

    taken = {sheet["person"] for sheet in sheets}
    if len(sheets) < 100 and new["flat_from"] <= len(items):
        value = rng.choice([new["lowest"], new["highest"], new["lowest"], new["highest"], rng.randint(new["lowest"], new["highest"])])
        by_scale = rng.sample(sorted({item["scale"] for item in items}), len({item["scale"] for item in items}))
        order = sorted(range(len(items)), key=lambda i: by_scale.index(items[i]["scale"]))
        kept = set(order[:new["flat_from"]]) if rng.random() < 0.7 else set(order)
        sheets.append({"person": _new_name(taken, rng),
                       "answers": [value if i in kept else _missing(new, rng) for i in range(len(items))]})
    if len(sheets) < 100:
        sheets.append({"person": _new_name(taken, rng), "answers": [_missing(new, rng) for _ in items]})

    sizes = list(Counter(item["scale"] for item in items).values())
    cuts = set(new["cuts"])
    for _ in range(min(5, 10 - len(cuts))):
        size = rng.choice(sizes)
        cuts.add(rng.randint(size * new["lowest"], size * new["highest"]))
    new["cuts"] = sorted(cuts)
    return new


def _move_limits(new, rng):
    """Moves max_missing and flat_from as far as no sheet that may be used comes to lie on the other side."""
    gone, same, most = set(), set(), _most_valid(new)
    for sheet in new["sheets"]:
        if _count(new, sheet) < most[sheet["person"]]:
            continue
        valid = [_is_valid(new, answer) for answer in sheet["answers"]]
        for name in {item["scale"] for item in new["items"]}:
            marks = [ok for ok, item in zip(valid, new["items"]) if item["scale"] == name]
            if any(marks):
                gone.add(marks.count(False))
        if len({answer for answer, ok in zip(sheet["answers"], valid) if ok}) == 1:
            same.add(sum(valid))
    limit, start = new["max_missing"], new["flat_from"]
    ends = {max([g for g in gone if g <= limit], default=0), min([g - 1 for g in gone if g > limit], default=40)}
    new["max_missing"] = rng.choice(sorted(ends - {limit}) or [limit])
    ends = {max([s + 1 for s in same if s < start], default=1), min([s for s in same if s >= start], default=start)}
    new["flat_from"] = rng.choice(sorted(ends - {start}) or [start])


def _add_unused(new, rng):
    """One more sheet of somebody: as many valid answers as their best but before it, or fewer and anywhere."""
    sheets, count = new["sheets"], len(new["items"])
    person = rng.choice(sheets)["person"]
    most = _most_valid(new)[person]
    last = max(i for i, sheet in enumerate(sheets) if sheet["person"] == person and _count(new, sheet) == most)
    if most == 0 or rng.random() < 0.5:
        given, place = most, rng.randint(0, last)
    else:
        given, place = rng.choice([most - 1, most - 1, rng.randint(0, most - 1)]), rng.randint(0, len(sheets))
        if rng.random() < 0.5:
            place = rng.randint(last + 1, len(sheets))
    kept, value = set(rng.sample(range(count), given)), rng.randint(new["lowest"], new["highest"])
    uniform = rng.random() < 0.25
    answers = [(value if uniform else rng.randint(new["lowest"], new["highest"])) if i in kept else _missing(new, rng)
               for i in range(count)]
    sheets.insert(place, {"person": person, "answers": answers})


def _shift(data, rng):
    """The range and all valid answers move by the same number; every sheet is there again under another name."""
    steps = [d for d in (-3, -2, -1, -1, -1, 1, 1, 1, 2, 3) if 0 <= data["lowest"] + d and data["highest"] + d <= 10]
    step = rng.choice(steps) if steps else 0
    copies = 0 < len(data["sheets"]) <= 50
    if not step and not copies:
        return None
    new = deepcopy(data)
    new["lowest"] += step
    new["highest"] += step
    for sheet in new["sheets"]:
        sheet["answers"] = [a + step if _is_valid(data, a) else None if _is_valid(new, a) else a for a in sheet["answers"]]
    if copies:
        taken = {sheet["person"] for sheet in data["sheets"]}
        other = {person: _new_name(taken, rng) for person in sorted(taken)}
        new["sheets"] += [{"person": other[s["person"]], "answers": list(s["answers"])} for s in new["sheets"]]
    return new


def _turn(data, rng):
    """In some scales every item changes its direction; the items of the others get any direction and swap scales."""
    new = deepcopy(data)
    names = sorted({item["scale"] for item in data["items"]})
    turned = {name for name in names if rng.random() < 0.6}
    others = [item for item in new["items"] if item["scale"] not in turned]
    scales = rng.sample([item["scale"] for item in others], len(others))
    for item, scale in zip(others, scales):
        item["scale"], item["reversed"] = scale, rng.random() < 0.5
    for item in new["items"]:
        if item["scale"] in turned:
            item["reversed"] = not item["reversed"]
    return new


def _empty_items(data, rng):
    """Every scale gets the same number of items nobody answered and max_missing rises by it. One scale may get more than
    max_missing of them, and there may be a new scale of one such item."""
    names = sorted({item["scale"] for item in data["items"]})
    room = 40 - len(data["items"])
    more = min(rng.choice([1, 1, 2, 3]), room // len(names), 40 - data["max_missing"])
    if more < 1:
        return None
    new = deepcopy(data)
    new["max_missing"] += more
    added = dict.fromkeys(names, more)
    room -= more * len(names)
    over = new["max_missing"] + 1 - more
    if over <= room and rng.random() < (0.6 if len(names) > 1 else 0.25):
        added[rng.choice(names)] += over
        room -= over
    if room:
        added[_new_name(set(names), rng)] = 1
    for name, number in added.items():
        for _ in range(number):
            place = rng.randint(0, len(new["items"]))
            new["items"].insert(place, {"scale": name, "reversed": rng.random() < 0.5})
            for sheet in new["sheets"]:
                sheet["answers"].insert(place, _missing(data, rng))
    return new


# ---------------------------------------------------------------- two outputs

def compare(name, data, output, changed, changed_output):
    compare_one = {"additions": _after_additions, "shift and copies": _after_shift,
                   "turned items": _after_turn, "empty items": _after_empty_items}[name]
    return next(compare_one(data, output, changed, changed_output), None)


def _column(output, name):
    """The entry of a scale and its scores, in the order of people."""
    k = next(k for k, row in enumerate(output["scales"]) if row["scale"] == name)
    return output["scales"][k], [person["scores"][k] for person in output["people"]]


def _who(people):
    return [(person["person"], person["flat"]) for person in people]


def _moved(name, output, changed_output, factor=1, plus=0):
    """What is wrong if every exact score of a scale became factor * score + plus, for the people of `output`."""
    row, scores = _column(output, name)
    new_row, new_scores = _column(changed_output, name)
    for old, new in zip(scores, new_scores):
        if (old is None) != (new is None):
            yield f"a score on {name} appeared or went away"
        if old and new:
            # The exact score lies within a half of the one shown, so the new one lies within these limits.
            ends = sorted(factor * (old["score"] + side) + plus + HALF for side in (-HALF, HALF))
            top = ceil(ends[1]) - 1 if factor > 0 else floor(ends[1])
            if not floor(ends[0]) <= new["score"] <= top:
                yield f"a score on {name} did not change as it must"
    if (row["mean"] is None) != (new_row["mean"] is None):
        yield f"the mean of {name} appeared or went away"
    if row["mean"] and Fraction(*new_row["mean"]) != factor * Fraction(*row["mean"]) + plus:
        yield f"the mean of {name} did not change as it must"


def _spread(row, new_row, factor=1):
    """What is wrong if n is the same and every difference from the mean was multiplied by factor."""
    if new_row["n"] != row["n"]:
        yield f"n of {row['scale']} changed"
    if (row["variance"] is None) != (new_row["variance"] is None):
        yield f"the variance of {row['scale']} appeared or went away"
    if row["variance"] and Fraction(*new_row["variance"]) != factor ** 2 * Fraction(*row["variance"]):
        yield f"the variance of {row['scale']} did not change as it must"


def _after_additions(data, output, changed, changed_output):
    people, new_people = output["people"], changed_output["people"]
    # Kind 3, "One sheet per person" and "Output": a sheet with fewer valid answers, or with as many but before the best, is
    # not used, so it changes nothing, not even the order. "Answers": all marks for missing count the same. "Scores" and "Flat
    # sheets": a limit that passes no sheet changes nothing. People who are new come last.
    if _who(new_people[:len(people)]) != _who(people):
        yield "additions without effect changed the people or who is flat"
    # Kind 3, "Scores", "Flat sheets" and "Statistics": nor do they change a score, and the two new people, one flat and one
    # without a valid answer, are not in the statistics.
    for row in output["scales"]:
        yield from _moved(row["scale"], output, changed_output)
        yield from _spread(row, _column(changed_output, row["scale"])[0])
    # Kind 3, "Scores": each cut that is added raises the band of the scores above it by one, and no other.
    added = set(changed["cuts"]) - set(data["cuts"])
    for row in output["scales"]:
        for old, new in zip(_column(output, row["scale"])[1], _column(changed_output, row["scale"])[1]):
            if old and new and new["band"] - old["band"] != sum(cut < old["score"] for cut in added):
                yield "the added cuts did not change a band as they must"
    for person in new_people[len(people):]:
        answers = next(sheet["answers"] for sheet in changed["sheets"] if sheet["person"] == person["person"])
        given = any(_is_valid(changed, answer) for answer in answers)
        # Kind 3, "Flat sheets": the added sheet with flat_from or more equal answers is flat, the empty one is not.
        if person["flat"] != given:
            yield "an added sheet is wrongly flat or not flat"
        # Kind 3, "Scores": the added person without a valid answer has no score.
        if not given and any(person["scores"]):
            yield "an added person without a valid answer has a score"
        # Kind 3, "Flat sheets": the added flat person gets scores like everyone else, so on a scale with nothing missing.
        for row, score in zip(changed_output["scales"], person["scores"]):
            if score is None and all(_is_valid(changed, answer) for answer, item in zip(answers, changed["items"])
                                     if item["scale"] == row["scale"]):
                yield "an added flat person has no score on a scale without missing answers"


def _after_shift(data, output, changed, changed_output):
    people, new_people = output["people"], changed_output["people"]
    step, copied = changed["lowest"] - data["lowest"], len(changed["sheets"]) > len(data["sheets"])
    count = len(data["sheets"])
    other = {old["person"]: new["person"] for old, new in zip(data["sheets"], changed["sheets"][count:])}
    # Kind 3, "Flat sheets", "One sheet per person" and "Output": equal answers stay equal and valid ones valid, and the
    # copies come after the others, in the same order.
    if _who(new_people) != _who(people) + [(other[p["person"]], p["flat"]) for p in people if copied]:
        yield "a shift with copies changed the people or who is flat"
    if copied and [p["scores"] for p in new_people[:len(people)]] != [p["scores"] for p in new_people[len(people):]]:
        yield "a copied sheet has other scores"
    sizes = Counter(item["scale"] for item in data["items"])
    for row in output["scales"]:
        name, n = row["scale"], row["n"]
        # Kind 3, "Answers" and "Scores": every item score moves by the step, so a score and the mean by step times items.
        yield from _moved(name, output, changed_output, plus=step * sizes[name])
        new_row = _column(changed_output, name)[0]
        if not copied:
            # Kind 3, "Statistics": a shift changes no difference from the mean.
            yield from _spread(row, new_row)
            continue
        # Kind 3, "Statistics": with everybody there twice, n and the sum of the squared differences are twice what they were.
        if new_row["n"] != 2 * n:
            yield f"copies did not double n of {name}"
        if n:
            squares = Fraction(*row["variance"]) * (n - 1) if n > 1 else 0
            if Fraction(*new_row["variance"]) * (2 * n - 1) != 2 * squares:
                yield f"copies did not double the squared differences of {name}"


def _after_turn(data, output, changed, changed_output):
    # Kind 3, "Flat sheets" and "One sheet per person": neither looks at reversed or at the scale of an item.
    if _who(changed_output["people"]) != _who(output["people"]):
        yield "the direction or the scale of items changed the people or who is flat"
    ends = data["lowest"] + data["highest"]
    for row in output["scales"]:
        pairs = [(old, new) for old, new in zip(data["items"], changed["items"]) if row["scale"] in (old["scale"], new["scale"])]
        if any(old["scale"] != new["scale"] for old, new in pairs):
            continue
        new_row = _column(changed_output, row["scale"])[0]
        turned = {old["reversed"] != new["reversed"] for old, new in pairs}
        if turned == {True}:
            # Kind 3, "Answers": every item score becomes lowest + highest minus itself; the differences only change sign.
            yield from _moved(row["scale"], output, changed_output, factor=-1, plus=ends * len(pairs))
            yield from _spread(row, new_row)
        elif turned == {False}:
            # Kind 3, "Scores": a scale does not depend on the items of the others.
            yield from _moved(row["scale"], output, changed_output)
            yield from _spread(row, new_row)
        else:
            # Kind 3, "Scores" and "Statistics": who has a score does not depend on the direction of an item.
            scores, new_scores = _column(output, row["scale"])[1], _column(changed_output, row["scale"])[1]
            if [s is None for s in scores] != [s is None for s in new_scores] or new_row["n"] != row["n"]:
                yield "the direction of items changed who has a score"


def _after_empty_items(data, output, changed, changed_output):
    # Kind 3, "Flat sheets" and "One sheet per person": only valid answers count, and there are no new ones.
    if _who(changed_output["people"]) != _who(output["people"]):
        yield "items nobody answered changed the people or who is flat"
    sizes = Counter(item["scale"] for item in data["items"])
    new_sizes = Counter(item["scale"] for item in changed["items"])
    more = changed["max_missing"] - data["max_missing"]
    for name in new_sizes:
        row, scores = _column(changed_output, name)
        if name not in sizes or new_sizes[name] - sizes[name] > changed["max_missing"]:
            # Kind 3, "Scores": more than max_missing added items without an answer, or no valid answer at all in an added
            # scale, leave nobody a score.
            if any(scores) or row["n"]:
                yield f"there is a score on {name}, where too much was added without an answer"
        elif new_sizes[name] - sizes[name] == more:
            # Kind 3, "Scores": each added item counts as the mean of the valid ones, so a score grows as the number of items.
            factor = Fraction(new_sizes[name], sizes[name])
            yield from _moved(name, output, changed_output, factor=factor)
            yield from _spread(_column(output, name)[0], row, factor)
