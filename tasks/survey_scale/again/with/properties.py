"""What must hold for every right answer, without working the answer out. Each property has its kind and its rule."""
from copy import deepcopy
from fractions import Fraction
from itertools import product
from math import gcd

HALF = Fraction(1, 2)


# ---------------------------------------------------------------- one output

def check(data, output):
    """Why `output` can't be right, or None."""
    return _shape(data, output) or _names(data, output) or _scores(data, output) or _statistics(data, output)


def _shape(data, output):
    # Kind 1 (shape): "Output": exactly these keys, whole numbers, one score per scale, null where the spec has null.
    if not _keys(output, "people", "scales") or type(output["people"]) is not list or type(output["scales"]) is not list:
        return "the output is not an object with the lists people and scales"
    for row in output["scales"]:
        if not _keys(row, "scale", "n", "mean", "variance") or type(row["scale"]) is not str or not _whole(row["n"]):
            return "an entry of scales has the wrong shape"
        # Kind 1 (shape): "`mean` is `null` if `n` is 0. `variance` is `null` if `n` is 0 or 1."
        for key, least in (("mean", 1), ("variance", 2)):
            if (row[key] is None) != (row["n"] < least):
                return f"{key} is null, or not null, against n"
            # Kind 1 (shape): fractions "in lowest terms with a positive denominator".
            if row[key] is not None and not _fraction(row[key]):
                return f"{key} is not a fraction in lowest terms"
    for entry in output["people"]:
        if not _keys(entry, "person", "flat", "scores") or type(entry["person"]) is not str:
            return "an entry of people has the wrong shape"
        if type(entry["flat"]) is not bool or type(entry["scores"]) is not list:
            return "flat or scores has the wrong type"
        if len(entry["scores"]) != len(output["scales"]):
            return "a person does not have one score per scale"
        for score in entry["scores"]:
            if score is not None and not (_keys(score, "score", "band") and _whole(score["score"]) and _whole(score["band"])):
                return "a score has the wrong shape"
    return None


def _names(data, output):
    # Kind 1 (names, order): "one entry per scale, in the order in which the scales first appear in `items`".
    names = [item["scale"] for item in data["items"]]
    shown = [row["scale"] for row in output["scales"]]
    if len(set(shown)) != len(shown) or set(shown) != set(names):
        return "scales does not have one entry per scale"
    if any(names.index(a) > names.index(b) for a, b in zip(shown, shown[1:])):
        return "the scales are out of order"
    # Kind 1 (names, no repeats): "one entry per person".
    people = [entry["person"] for entry in output["people"]]
    if len(set(people)) != len(people) or set(people) != {sheet["person"] for sheet in data["sheets"]}:
        return "people does not have one entry per person"
    # Kind 1 (order): people stand in the order of some choice of one sheet each.
    place = -1
    for person in people:
        later = [i for i, sheet in enumerate(data["sheets"]) if sheet["person"] == person and i > place]
        if not later:
            return "the people are in an order that no choice of sheets gives"
        place = later[0]
    return None


def _scores(data, output):
    low, high, cuts, size = data["lowest"], data["highest"], data["cuts"], _sizes(data)
    seen = []
    for entry in output["people"]:
        for row, score in zip(output["scales"], entry["scores"]):
            if score is None:
                continue
            k = size[row["scale"]]
            # Kind 1 (bounds): every item score, replaced ones too, lies from `lowest` to `highest`.
            if not k * low <= score["score"] <= k * high:
                return "a score is outside the range of its scale"
            # Kind 1 (bounds): the band counts cuts below a score that lies in the range of the scale.
            if not sum(cut < k * low for cut in cuts) <= score["band"] <= sum(cut < k * high for cut in cuts):
                return "a band is outside the range of its scale"
            # Kind 1 (bounds): cuts are different whole numbers from 0, so no more than `score` of them lie below it.
            if score["band"] > score["score"]:
                return "a band counts more cuts than there are numbers below the score"
            seen.append((score["score"], score["band"]))
    # Kind 1 (order, bounds): a higher score has no lower band, and cuts are different whole numbers.
    seen.sort()
    for (score, band), (above, higher) in zip(seen, seen[1:]):
        if not 0 <= higher - band <= above - score:
            return "two bands do not fit their two scores"
    # Kind 1 (names): no missing answer on any sheet of a person, so there is a score on every scale (max_missing >= 0).
    gaps = {sheet["person"] for sheet in data["sheets"] if not all(_valid(data, a) for a in sheet["answers"])}
    if any(None in entry["scores"] for entry in output["people"] if entry["person"] not in gaps):
        return "a person without missing answers lacks a score"
    return None


def _statistics(data, output):
    size = _sizes(data)
    for i, row in enumerate(output["scales"]):
        having = [(entry["flat"], entry["scores"][i]["score"]) for entry in output["people"] if entry["scores"][i]]
        # Kind 2 (inside the output): the scores of a scale are those of the `n` people and those of flat sheets.
        n = row["n"]
        if n + sum(flat for flat, _ in having) != len(having):
            return "n and the flat people do not add up to the people with a score"
        if not n:
            continue
        shown, mean = [score for flat, score in having if not flat], Fraction(*row["mean"])
        # Kind 1 (bounds): a mean of scores lies in the range of the scale.
        if not size[row["scale"]] * data["lowest"] <= mean <= size[row["scale"]] * data["highest"]:
            return "a mean is outside the range of its scale"
        # Kind 2 (inside the output): rounding moves each score by at most a half, so the totals differ by at most n halves.
        # An exact half is rounded up, so a total of several can't be n halves above the shown one.
        over = mean * n - sum(shown)
        if abs(over) > n * HALF or n > 1 and over == n * HALF:
            return "the mean does not fit the total of the scores shown"
        if n > 1:
            # Kind 1 (bounds): n numbers within a range of width w; the shown width is off by less than 1 or by 1.
            variance, width = Fraction(*row["variance"]), max(shown) - min(shown)
            if not Fraction(max(0, width - 1) ** 2, 2 * (n - 1)) <= variance <= Fraction(n * (width + 1) ** 2, 4 * (n - 1)):
                return "the variance does not fit the spread of the scores shown"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    """[(name, changed input)]; `data` stays as it is."""
    made = [("extras", _extras(data, rng)), ("grown", _grown(data, rng)), ("limit", _limit(data, rng)),
            ("mirrored", _mirrored(data, rng))]
    made.append(rng.choice([("past", _past(data, rng)), ("newcomers", _newcomers(data, rng)),
                            ("newcomers", _newcomers(data, rng))]))
    return [(name, changed) for name, changed in made if changed is not None and changed != data]


def _extras(data, rng):
    """Adds sheets with fewer valid answers than one the person has, a new person with a flat sheet, and one cut."""
    new, count = deepcopy(data), len(data["items"])
    room = 100 - len(data["sheets"])
    sources = {}
    for sheet in data["sheets"]:
        if any(_valid(data, a) for a in sheet["answers"]):
            sources.setdefault(sheet["person"], []).append(sheet)
    for person in rng.sample(list(sources), min(len(sources), 8, max(0, room - 1))):
        source = rng.choice(sources[person])["answers"]
        answers = [_any(data, rng) if _valid(data, a) else _missing(data, rng) for a in source]
        answers[rng.choice([i for i, a in enumerate(source) if _valid(data, a)])] = _missing(data, rng)
        place = len(new["sheets"]) if rng.random() < 0.6 else 0
        new["sheets"].insert(place, {"person": person, "answers": answers})
    if room and data["flat_from"] <= count:
        answers = [_any(data, rng)] * count
        for i in rng.sample(range(count), rng.choice([count - data["flat_from"], rng.randint(0, count - data["flat_from"])])):
            answers[i] = _missing(data, rng)
        new["sheets"].append({"person": _fresh(data, 1)[0], "answers": answers})
    if len(data["cuts"]) < 10:
        size = rng.choice(list(_sizes(data).values()))
        free = [c for c in range(size * data["lowest"], size * data["highest"] + 1) if c not in data["cuts"] and c <= 400]
        if free:
            new["cuts"] = sorted([*data["cuts"], rng.choice(free)])
    return new


def _grown(data, rng):
    """Adds one empty item to every scale with a limit one higher, a scale of one empty item, and a double of everyone."""
    new, scales = deepcopy(data), list(_sizes(data))
    if len(data["items"]) + len(scales) + 1 <= 40 and data["max_missing"] < 40:
        new["max_missing"] += 1
        for name in [*scales, _fresh_scale(data)]:
            place = rng.randint(0, len(new["items"]))
            new["items"].insert(place, {"scale": name, "reversed": rng.random() < 0.5})
            for sheet in new["sheets"]:
                sheet["answers"].insert(place, _missing(data, rng))
    if len(data["sheets"]) <= 50:
        people = list(dict.fromkeys(sheet["person"] for sheet in data["sheets"]))
        double = dict(zip(people, _fresh(data, len(people))))
        new["sheets"] += [{"person": double[s["person"]], "answers": list(s["answers"])} for s in new["sheets"]]
    return new


def _limit(data, rng):
    """Blanks answers of people with one sheet until `max_missing` are missing, on scales with no more than that missing."""
    new, single = deepcopy(data), _single(data)
    for sheet in new["sheets"]:
        if sheet["person"] in single:
            for places in _places(data).values():
                _blank_to(data, rng, sheet["answers"], places, data["max_missing"])
    return new


def _past(data, rng):
    """Blanks answers of people with one sheet on one scale, until more than `max_missing` or all are missing."""
    new, single = deepcopy(data), _single(data)
    for sheet in new["sheets"]:
        if sheet["person"] in single:
            places = rng.choice(list(_places(data).values()))
            _blank_to(data, rng, sheet["answers"], places, min(len(places), data["max_missing"] + 1), True)
    return new


def _blank_to(data, rng, answers, places, wanted, whole=False):
    if len(places) <= wanted and not whole:
        return
    valid = [i for i in places if _valid(data, answers[i])]
    for i in rng.sample(valid, max(0, wanted - (len(places) - len(valid)))):
        answers[i] = _missing(data, rng)


def _mirrored(data, rng):
    """Turns every `reversed` around, moves range and valid answers by one, writes gaps another way, reorders the items."""
    move = rng.choice([1] * (data["highest"] < 10) + [-1] * (data["lowest"] > 0) or [0])
    new = deepcopy(data)
    new["lowest"] += move
    new["highest"] += move
    order = rng.sample(range(len(data["items"])), len(data["items"]))
    new["items"] = [{"scale": data["items"][i]["scale"], "reversed": not data["items"][i]["reversed"]} for i in order]
    for sheet in new["sheets"]:
        old = sheet["answers"]
        sheet["answers"] = [old[i] + move if _valid(data, old[i]) else _missing(new, rng) for i in order]
    return new


def _newcomers(data, rng):
    """Adds new people whose sheets are nearly flat, and gives one person a full last sheet that another one has too."""
    new, items, count = deepcopy(data), data["items"], len(data["items"])
    low, high = data["lowest"], data["highest"]
    value = rng.choice([v for v in range(low, high + 1) if 2 * v != low + high])
    sheets = []
    few = min(count, data["flat_from"] - 1)
    if few:
        answers = [value] * count
        for i in rng.sample(range(count), count - few):
            answers[i] = _missing(data, rng)
        sheets.append(answers)
    if len({item["reversed"] for item in items}) == 2:
        sheets.append([low + high - value if item["reversed"] else value for item in items])
    if count > 1:
        other = rng.choice([v for v in range(low, high + 1) if v != value])
        names = list(_sizes(data))
        odd = rng.choice(names) if len(names) > 1 and rng.random() < 0.5 else None
        place = rng.randrange(count)
        sheets.append([other if (item["scale"] == odd if odd else i == place) else value for i, item in enumerate(items)])
    if len(data["sheets"]) + len(sheets) + 1 > 100:
        return None
    new["sheets"] += [{"person": name, "answers": a} for name, a in zip(_fresh(data, len(sheets)), sheets)]
    models = [s for s in data["sheets"] if s["person"] in _single(data) and all(_valid(data, a) for a in s["answers"])]
    if models:
        model = rng.choice(models)
        others = sorted({s["person"] for s in data["sheets"]} - {model["person"]})
        if others:
            new["sheets"].append({"person": rng.choice(others), "answers": list(model["answers"])})
    return new


# ---------------------------------------------------------------- two outputs

def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    return {"extras": _after_extras, "grown": _after_grown, "limit": _after_limit, "past": _after_past,
            "mirrored": _after_mirrored, "newcomers": _after_newcomers}[name](data, output, changed, changed_output)


def _after_extras(data, output, changed, after):
    before, now = output["people"], after["people"]
    # Kind 3: "only the one with the most valid answers is used": a sheet with fewer than another one has no effect.
    if [e["person"] for e in now[:len(before)]] != [e["person"] for e in before]:
        return "sheets with fewer valid answers changed the people or their order"
    added = [cut for cut in changed["cuts"] if cut not in data["cuts"]]
    for old, new in zip(before, now):
        if old["flat"] != new["flat"]:
            return "sheets with fewer valid answers changed who is flat"
        for a, b in zip(old["scores"], new["scores"]):
            if (a and a["score"]) != (b and b["score"]):
                return "sheets with fewer valid answers changed a score"
            # Kind 3: "the number of cuts that lie below the score shown": one more cut counts for the scores above it only.
            if a and b["band"] - a["band"] != sum(cut < a["score"] for cut in added):
                return "one more cut changed a band in the wrong way"
    # Kind 3: at least `flat_from` valid answers, all the same number: the added person is flat.
    if any(not entry["flat"] for entry in now[len(before):]):
        return "the added flat sheet is not flat"
    # Kind 3: "they are left out of the statistics": the added flat person has no effect there.
    if output["scales"] != after["scales"]:
        return "sheets that do not count changed the statistics"
    return None


def _after_grown(data, output, changed, after):
    size, larger = _sizes(data), _sizes(changed)
    before, now = output["people"], after["people"]
    times = len(changed["sheets"]) // len(data["sheets"]) if data["sheets"] else 1
    if len(now) != times * len(before):
        return "doubling everyone did not double the people"
    rows, columns = {row["scale"]: row for row in after["scales"]}, [row["scale"] for row in after["scales"]]
    # Kind 3: "at least one is valid": nobody has a score on the added scale, which has only an empty item.
    for i, name in enumerate(columns):
        if name not in size and (rows[name]["n"] or any(entry["scores"][i] for entry in now)):
            return "a scale without answers has a score"
    for old, new in zip(before * times, now):
        # Kind 3: flat looks at valid answers only, and the double has the same ones.
        if old["flat"] != new["flat"]:
            return "empty items or a double changed who is flat"
        for row, a in zip(output["scales"], old["scores"]):
            b, ratio = new["scores"][columns.index(row["scale"])], Fraction(larger[row["scale"]], size[row["scale"]])
            # Kind 3: one more missing answer and a limit one higher leave everyone's right to a score as it was.
            if (a is None) != (b is None):
                return "one more empty item, with a limit one higher, changed who has a score"
            # Kind 3: a missing answer counts as the mean of the scale's others, so the exact score grows with the size.
            if a and not (a["score"] - HALF) * ratio - HALF < b["score"] <= (a["score"] + HALF) * ratio + HALF:
                return "an empty item did not count as the mean of the others"
    for row in output["scales"]:
        new, ratio, n = rows[row["scale"]], Fraction(larger[row["scale"]], size[row["scale"]]), row["n"]
        if new["n"] != times * n:
            return "doubling everyone did not double n"
        # Kind 3: the mean is that of the exact scores, which grow with the size of the scale; a double leaves it as it is.
        if n and Fraction(*new["mean"]) != Fraction(*row["mean"]) * ratio:
            return "the mean did not grow with the exact scores"
        # Kind 3: the sum of squares doubles with the people and grows with the square; it is divided by `n - 1`.
        if times * n > 1:
            squares = Fraction(*row["variance"]) * (n - 1) if n > 1 else 0
            if Fraction(*new["variance"]) * (times * n - 1) != times * squares * ratio ** 2:
                return "the variance did not follow the exact scores and n - 1"
    return None


def _after_limit(data, output, changed, after):
    if [e["person"] for e in output["people"]] != [e["person"] for e in after["people"]]:
        return "blank answers on people's only sheets changed the order"
    touched = _touched(data, changed)
    for old, new in zip(output["people"], after["people"]):
        # Kind 3: "at most `max_missing` answers are missing and at least one is valid": still so, so the score stays.
        if [s is None for s in old["scores"]] != [s is None for s in new["scores"]]:
            return "blanking answers up to the limit changed who has a score"
        # Kind 3: a person's result depends on that person's sheets only.
        if old["person"] not in touched and old != new:
            return "blank answers of others changed a person's result"
    return None


def _after_past(data, output, changed, after):
    if [e["person"] for e in output["people"]] != [e["person"] for e in after["people"]]:
        return "blank answers on people's only sheets changed the order"
    touched = _touched(data, changed)
    for old, new in zip(output["people"], after["people"]):
        for row, a, b in zip(output["scales"], old["scores"], new["scores"]):
            if row["scale"] in touched.get(old["person"], ()):
                # Kind 3: more than `max_missing` answers, or all, were made missing: there is no score any more.
                if b is not None:
                    return "a scale blanked past the limit still has a score"
            # Kind 3: a missing answer is replaced from "the valid answers of that scale": other scales stay as they are.
            elif a != b:
                return "blank answers in one scale changed another"
    return None


def _after_mirrored(data, output, changed, after):
    size, total = _sizes(data), data["lowest"] + changed["highest"]
    columns = [row["scale"] for row in after["scales"]]
    # Kind 3: the choice of sheets and flatness depend on which answers are valid and equal, and that stays.
    if [(e["person"], e["flat"]) for e in output["people"]] != [(e["person"], e["flat"]) for e in after["people"]]:
        return "turning the items around changed the people or who is flat"
    for i, row in enumerate(output["scales"]):
        j, both = columns.index(row["scale"]), size[row["scale"]] * total
        # Kind 3: `lowest + highest - answer`: each item score and its new one add up to the same number, so do exact scores.
        # Shown ones do too, or to one more where both are an exact half, "rounded up".
        for old, new in zip(output["people"], after["people"]):
            a, b = old["scores"][i], new["scores"][j]
            if (a is None) != (b is None):
                return "turning the items around changed who has a score"
            if a and a["score"] + b["score"] - both not in (0, 1):
                return "a score and its mirror image do not add up"
        new = after["scales"][j]
        # Kind 3: the mean turns around with the exact scores, the variance stays.
        if row["n"] != new["n"] or row["variance"] != new["variance"]:
            return "turning the items around changed n or the variance"
        if row["n"] and Fraction(*row["mean"]) + Fraction(*new["mean"]) != both:
            return "a mean and its mirror image do not add up"
    return None


def _after_newcomers(data, output, changed, after):
    known = {sheet["person"] for sheet in data["sheets"]}
    added = changed["sheets"][len(data["sheets"]):]
    moved = next((sheet for sheet in added if sheet["person"] in known), None)
    stay = [entry for entry in output["people"] if not moved or entry["person"] != moved["person"]]
    now = after["people"]
    # Kind 3: a person's result depends on that person's sheets only, and new sheets stand last.
    if now[:len(stay)] != stay:
        return "sheets of others changed a person's result or place"
    # Kind 3: "at least `flat_from` valid answers and they are all the same number as given": the new people lack one of the two.
    if any(entry["flat"] for entry in now if entry["person"] not in known):
        return "a sheet that is not flat is given as flat"
    if moved:
        # Kind 3: no sheet has more valid answers than a full one, and "the one that comes last in `sheets` is used".
        if now[-1]["person"] != moved["person"]:
            return "a full last sheet is not the one that is used"
        # Kind 3: the full sheet has the same answers as another person's only sheet, so the results are the same.
        model = next(s["person"] for s in data["sheets"]
                     if s["person"] in _single(data) and s["person"] != moved["person"] and s["answers"] == moved["answers"])
        twin = next(entry for entry in now if entry["person"] == model)
        if (twin["flat"], twin["scores"]) != (now[-1]["flat"], now[-1]["scores"]):
            return "two people with the same answers have different results"
    return None


# ---------------------------------------------------------------- helpers

def _keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _whole(value):
    return type(value) is int and value >= 0


def _fraction(value):
    return (type(value) is list and len(value) == 2 and all(map(_whole, value)) and value[1] > 0
            and gcd(*value) == 1)


def _valid(data, answer):
    return answer is not None and data["lowest"] <= answer <= data["highest"]


def _any(data, rng):
    return rng.randint(data["lowest"], data["highest"])


def _missing(data, rng):
    return rng.choice([None, 99, data["highest"] + 1] + ([data["lowest"] - 1] if data["lowest"] else []))


def _places(data):
    """{scale: places of its items}"""
    places = {}
    for i, item in enumerate(data["items"]):
        places.setdefault(item["scale"], []).append(i)
    return places


def _sizes(data):
    return {name: len(places) for name, places in _places(data).items()}


def _single(data):
    """The people with exactly one sheet."""
    people = [sheet["person"] for sheet in data["sheets"]]
    return {person for person in people if people.count(person) == 1}


def _touched(data, changed):
    """{person: scales in which an answer was changed}"""
    touched = {}
    for old, new in zip(data["sheets"], changed["sheets"]):
        for item, a, b in zip(data["items"], old["answers"], new["answers"]):
            if a != b:
                touched.setdefault(old["person"], set()).add(item["scale"])
    return touched


def _fresh(data, count):
    """Names of `count` people who have no sheet."""
    taken = {sheet["person"] for sheet in data["sheets"]}
    names = (a + b + "q" for a in "nbzkc" for b in "abcdefghijklmnopqrstuvwxyz")
    return [name for name, _ in zip((name for name in names if name not in taken), range(count))]


def _fresh_scale(data):
    names = _sizes(data)
    return next(name for name in map("".join, product("mnopqr", repeat=3)) if name not in names)
