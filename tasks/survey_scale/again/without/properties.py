"""Properties of right answers to survey_scale. Kinds: 1 a fact about the output, 2 a conserved total, 3 a known change."""
import string
from collections import Counter
from fractions import Fraction
from math import ceil, floor, gcd

HALF = Fraction(1, 2)


# ---- one output ----

def check(data, output):
    return _shape(data, output) or _facts(data, output)


def _shape(data, output):
    # Kind 1. "Objects have exactly the keys shown. Numbers are integers."
    if not _keys(output, "people", "scales") or type(output["people"]) is not list or type(output["scales"]) is not list:
        return "the output is not an object with the lists people and scales"
    sizes = _sizes(data)
    for row in output["scales"]:
        if not _keys(row, "scale", "n", "mean", "variance") or type(row["n"]) is not int:
            return "an entry of scales does not have the right shape"
        for field in ("mean", "variance"):
            # Kind 1. "fractions [numerator, denominator] in lowest terms with a positive denominator"
            if row[field] is not None and not _fraction(row[field]):
                return f"{field} is not a fraction in lowest terms with a positive denominator"
    # Kind 1. "`scales` has one entry per scale, in the order in which the scales first appear in `items`."
    if [row["scale"] for row in output["scales"]] != list(sizes):
        return "scales are not the scales of the items in order of first appearance"
    for entry in output["people"]:
        if not _keys(entry, "person", "flat", "scores") or type(entry["flat"]) is not bool:
            return "an entry of people does not have the right shape"
        # Kind 1. "`scores` has one entry per scale"
        if type(entry["scores"]) is not list or len(entry["scores"]) != len(sizes):
            return "scores does not have one entry per scale"
        for score in entry["scores"]:
            if score is not None and not (_keys(score, "score", "band") and type(score["score"]) is int
                                          and type(score["band"]) is int):
                return "a score does not have the right shape"
    # Kind 1. "`people` has one entry per person"
    names = [entry["person"] for entry in output["people"]]
    if len(names) != len(set(names)) or set(names) != {sheet["person"] for sheet in data["sheets"]}:
        return "people does not have one entry per person"
    # Kind 1. "in the order in which the sheets that are used stand in `sheets`"
    rest = iter(sheet["person"] for sheet in data["sheets"])
    if not all(name in rest for name in names):
        return "people are in an order in which their sheets do not stand"
    return None


def _facts(data, output):
    sizes = _sizes(data)
    sheets = {}
    for sheet in data["sheets"]:
        sheets.setdefault(sheet["person"], []).append([_valid(data, answer) for answer in sheet["answers"]])
    for entry in output["people"]:
        # Kind 1, bound. "at least `flat_from` valid answers"
        if entry["flat"] and max(map(sum, sheets[entry["person"]])) < data["flat_from"]:
            return f"{entry['person']} is flat with fewer than flat_from valid answers"
    for place, (name, size) in enumerate(sizes.items()):
        own = [i for i, item in enumerate(data["items"]) if item["scale"] == name]
        shown = []
        for entry in output["people"]:
            score = entry["scores"][place]
            if score is None:
                # Kind 1. "A person gets a score on every scale on which at most `max_missing` answers are missing"
                if all(sheet[i] for sheet in sheets[entry["person"]] for i in own):
                    return f"{entry['person']} has no score on {name}, where nothing is missing"
                continue
            # Kind 1, bound. The sum over the items of the scale, each score from `lowest` to `highest`.
            if not data["lowest"] * size <= score["score"] <= data["highest"] * size:
                return f"the score of {entry['person']} on {name} is out of bounds"
            # Kind 1, bound. "the number of cuts"
            if not 0 <= score["band"] <= len(data["cuts"]):
                return f"the band of {entry['person']} on {name} is out of bounds"
            if not entry["flat"]:
                shown.append(score["score"])
        row = output["scales"][place]
        # Kind 1, bound. "`n` is the number of people who have a score on it and are not left out."
        if not 0 <= row["n"] <= len(shown):
            return f"n of {name} is more than the people who can count"
        # Kind 1. "`mean` is `null` if `n` is 0. `variance` is `null` if `n` is 0 or 1."
        if (row["mean"] is None) != (row["n"] == 0) or (row["variance"] is None) != (row["n"] < 2):
            return f"mean or variance of {name} is null, or not, against n"
        # Kind 1, bound. A sum of squares is not negative.
        if row["variance"] is not None and row["variance"][0] < 0:
            return f"the variance of {name} is negative"
        # Kind 2. n times the mean is the total of the exact scores, each within rounding of the score shown.
        if row["n"] and row["n"] == len(shown) and not _rounds_to(_total(row), shown):
            return f"the mean of {name} does not fit the scores shown"
    # Kind 1, order. "The band of a score is the number of cuts that lie below the score shown."
    pairs = sorted({(score["score"], score["band"]) for entry in output["people"] for score in entry["scores"] if score})
    for (score, band), (higher, other) in zip(pairs, pairs[1:]):
        if score == higher or band > other:
            return f"the bands of the scores {score} and {higher} do not go up with the score"
    return None


# ---- changed inputs ----

def changes(data, rng):
    made = [("nothing new but a twin and cuts", _twin(data, rng)), ("nobody flat", _unflat(data, rng)),
            ("scales turned round", _turned(data, rng)), ("scales enlarged", _enlarged(data, rng))]
    return [(name, changed) for name, changed in made if changed is not None]


def _twin(data, rng):
    """Missing answers written differently, a wider range with the same sum of its ends, sheets that are not used, more
    cuts, and a new person with the same sheets as another."""
    wider = rng.randint(1, room) if (room := min(data["lowest"], 10 - data["highest"])) else 0
    lowest, highest = data["lowest"] - wider, data["highest"] + wider
    codes = [None, 99, highest + 1] + ([lowest - 1] if lowest else [])
    sheets = [{"person": sheet["person"],
               "answers": [answer if _valid(data, answer) else rng.choice(codes) for answer in sheet["answers"]]}
              for sheet in data["sheets"]]
    people = list(dict.fromkeys(sheet["person"] for sheet in sheets))
    if people:
        person, twin = rng.choice(people), _new_name(rng, people)
        copies = sum(sheet["person"] == person for sheet in sheets)
        if len(sheets) + copies <= 100:
            sheets = [{"person": name, "answers": list(sheet["answers"])} for sheet in sheets
                      for name in ([person, twin] if sheet["person"] == person else [sheet["person"]])]
    rng.shuffle(people)
    for person in people[:8]:
        for later in (False, True):
            if len(sheets) == 100:
                break
            place = rng.choice([i for i, sheet in enumerate(sheets) if sheet["person"] == person])
            valid = sum(lowest <= answer <= highest for answer in sheets[place]["answers"] if answer is not None)
            if later and not valid:
                continue
            answers = [rng.choice(codes[1:]) for _ in data["items"]]
            same = rng.randint(data["lowest"], data["highest"]) if rng.random() < 0.3 else None
            for i in rng.sample(range(len(answers)), valid - later):
                answers[i] = rng.randint(data["lowest"], data["highest"]) if same is None else same
            place = rng.randint(place + 1, len(sheets)) if later else rng.randint(0, place)
            if place < len(sheets) and sheets[place]["person"] == twin:  # the twin's sheets stay next to the other's
                place += 1 if later else -1
            sheets.insert(place, {"person": person, "answers": answers})
    size = rng.choice(list(_sizes(data).values()))
    middle = rng.randint(data["lowest"] * size, data["highest"] * size)
    free = sorted(set(range(401)) - set(data["cuts"]), key=lambda cut: (abs(cut - middle), cut))
    cuts = sorted(data["cuts"] + free[:10 - len(data["cuts"])])
    return {**_copy(data), "lowest": lowest, "highest": highest, "sheets": sheets, "cuts": cuts}


def _unflat(data, rng):
    """Some items turned round together with their answers, a new scale with an answer that differs from another one of
    the sheet, and a new scale without valid answers."""
    room = 39 - len(data["items"])
    if room < 0:
        return None
    changed = _copy(data)
    both = data["lowest"] + data["highest"]
    for i, item in enumerate(changed["items"]):
        if rng.random() < 0.5:
            item["reversed"] = not item["reversed"]
            for sheet in changed["sheets"]:
                if _valid(data, sheet["answers"][i]):
                    sheet["answers"][i] = both - sheet["answers"][i]
    names = [item["scale"] for item in data["items"]]
    answered = _new_name(rng, names)
    empty = _new_name(rng, [*names, answered])
    column = []
    for sheet in changed["sheets"]:
        given = [answer for answer in sheet["answers"] if _valid(data, answer)]
        others = [a for a in range(data["lowest"], data["highest"] + 1) if given and a != given[0]]
        column.append(rng.choice(others) if others else None)
    _insert(changed, rng.randint(0, len(names)), {"scale": answered, "reversed": rng.random() < 0.5}, column)
    if room:
        for _ in range(rng.randint(1, max(1, min(room, data["max_missing"], 4)))):
            _insert(changed, rng.randint(0, len(changed["items"])), {"scale": empty, "reversed": rng.random() < 0.5},
                    [rng.choice([None, 99]) for _ in column])
    return changed


def _turned(data, rng):
    """`reversed` is the other way round for all items of some scales, with the same answers."""
    names = list(_sizes(data))
    some = rng.sample(names, rng.randint(1, max(1, len(names) - 1)))
    changed = _copy(data)
    for item in changed["items"]:
        if item["scale"] in some:
            item["reversed"] = not item["reversed"]
    return changed


def _enlarged(data, rng):
    """Every item twice, with the same answers, and one more item per scale that nobody answered. Without room for that,
    only the latter."""
    names = list(_sizes(data))
    changed = _copy(data)
    if 2 * len(data["items"]) + len(names) <= 40:
        changed["items"] = [dict(item) for item in data["items"] for _ in range(2)]
        for sheet in changed["sheets"]:
            sheet["answers"] = [answer for answer in sheet["answers"] for _ in range(2)]
        changed["max_missing"] = min(40, 2 * data["max_missing"] + 2)
        changed["flat_from"] = min(40, 2 * data["flat_from"] - 1)
    elif len(data["items"]) + len(names) <= 40:
        changed["max_missing"] = min(40, data["max_missing"] + 1)
    else:
        return None
    for name in names:
        _insert(changed, rng.randint(0, len(changed["items"])), {"scale": name, "reversed": rng.random() < 0.5},
                [rng.choice([None, 99]) for _ in changed["sheets"]])
    return changed


# ---- two outputs ----

def compare(name, data, output, changed, changed_output):
    old, new = _by_name(output), _by_name(changed_output)
    if name == "nothing new but a twin and cuts":
        return _compare_twin(data, old, changed, new)
    # Kind 3. The same people, and their used sheets in the same order.
    if list(old[0]) != list(new[0]):
        return f"{name}: the people or their order changed"
    if name == "nobody flat":
        return _compare_unflat(data, old, changed, new)
    # Kind 3. The valid answers as given are the same numbers, and the limit on their number moved with their number.
    for person in old[0]:
        if old[0][person][0] != new[0][person][0]:
            return f"{name}: flat changed for {person}"
    if name == "scales turned round":
        return _compare_turned(data, old, changed, new)
    return _compare_enlarged(data, old, changed, new)


def _compare_twin(data, old, changed, new):
    added = [person for person in new[0] if person not in old[0]]
    # Kind 3. "only the one with the most valid answers is used", of several the last. The twin's sheets stand next to
    # those of the other person.
    if [person for person in new[0] if person not in added] != list(old[0]):
        return "sheets that are not used changed the people or their order"
    more = set(changed["cuts"]) - set(data["cuts"])
    for person, (flat, scores) in old[0].items():
        # Kind 3. Neither unused sheets nor the way a missing answer is written nor unused ends of the range matter.
        if new[0][person][0] != flat:
            return f"flat changed for {person} without a reason"
        for scale, score in scores.items():
            other = new[0][person][1][scale]
            if _shown(score) != _shown(other):
                return f"the score of {person} on {scale} changed without a reason"
            # Kind 3. "the number of cuts that lie below the score shown": each added cut below it counts one more.
            if score and other["band"] != score["band"] + sum(cut < score["score"] for cut in more):
                return f"the band of {person} on {scale} does not fit the added cuts"
    twins = []
    for twin in added:
        original = next(a["person"] for a, b in zip(changed["sheets"], changed["sheets"][1:]) if b["person"] == twin)
        order = list(new[0])
        # Kind 3. The same sheets give the same entry, right after the other one.
        if order.index(twin) != order.index(original) + 1 or new[0][twin] != new[0][original]:
            return f"{twin} has the same sheets as {original} but not the same entry after it"
        twins.append(new[0][twin])
    for scale in old[1]:
        # Kind 3. One more exact score in the statistics, or none if the twin is flat or has no score.
        extra = [scores[scale]["score"] for flat, scores in twins if not flat and scores[scale]]
        if reason := _grown(old[1][scale], new[1][scale], extra):
            return f"a twin added: {reason} on {scale}"
    return None


def _compare_unflat(data, old, changed, new):
    for person, (_, scores) in old[0].items():
        # Kind 3. "they are all the same number as given": the added answer differs from another one.
        if new[0][person][0]:
            return f"{person} is still flat after an answer that differs was added"
        # Kind 3. "`lowest + highest - answer`": turning an item and its answers round leaves the item score as it was.
        # "People with a flat sheet get scores and bands like everyone else".
        for scale, score in scores.items():
            if new[0][person][1][scale] != score:
                return f"the score of {person} on {scale} changed though no item score did"
    for scale in new[1]:
        if scale in old[1]:
            # Kind 3. "they are left out of the statistics": those who were flat are now in.
            extra = [scores[scale]["score"] for flat, scores in old[0].values() if flat and scores[scale]]
            if reason := _grown(old[1][scale], new[1][scale], extra):
                return f"nobody flat any more: {reason} on {scale}"
        elif not any(_valid(changed, sheet["answers"][i]) for sheet in changed["sheets"]
                     for i, item in enumerate(changed["items"]) if item["scale"] == scale):
            # Kind 3. "and at least one is valid": the scale added without valid answers gives nobody a score.
            if new[1][scale]["n"] or any(scores[scale] for _, scores in new[0].values()):
                return f"somebody has a score on {scale}, added without valid answers"
    return None


def _compare_turned(data, old, changed, new):
    sizes = _sizes(data)
    turned = {a["scale"] for a, b in zip(data["items"], changed["items"]) if a["reversed"] != b["reversed"]}
    for scale, size in sizes.items():
        row, other = old[1][scale], new[1][scale]
        if scale not in turned:
            # Kind 3. Nothing changed for this scale.
            if row != other or any(old[0][p][1][scale] != new[0][p][1][scale] for p in old[0]):
                return f"{scale} changed though only other scales were turned round"
            continue
        # Kind 3. "`lowest + highest - answer`": every item score, and with it every exact score, is mirrored.
        both = (data["lowest"] + data["highest"]) * size
        for person in old[0]:
            a, b = _shown(old[0][person][1][scale]), _shown(new[0][person][1][scale])
            if (a is None) != (b is None):
                return f"{person} has a score on {scale} only before or after turning it round"
            # Kind 3. "an exact half rounded up", so the two scores shown add up to the same total or one more.
            if a is not None and a + b not in (both, both + 1):
                return f"the score of {person} on {scale} is not mirrored"
        if row["n"] != other["n"] or row["variance"] != other["variance"]:
            return f"n or variance of {scale} changed when it was turned round"
        if row["n"] and Fraction(*row["mean"]) + Fraction(*other["mean"]) != both:
            return f"the mean of {scale} is not mirrored"
    return None


def _compare_enlarged(data, old, changed, new):
    # Kind 3. "Each missing answer in the scale is replaced by the mean": every exact score grows like the number of
    # items. The limit on missing answers moved with their number, so the same people have scores.
    after = _sizes(changed)
    for scale, size in _sizes(data).items():
        times = Fraction(after[scale], size)
        for person in old[0]:
            a, b = _shown(old[0][person][1][scale]), _shown(new[0][person][1][scale])
            if (a is None) != (b is None):
                return f"{person} has a score on {scale} only before or after enlarging it"
            if a is not None and not floor((a - HALF) * times + HALF) <= b < ceil((a + HALF) * times + HALF):
                return f"the score of {person} on {scale} did not grow with the scale"
        row, other = old[1][scale], new[1][scale]
        if row["n"] != other["n"]:
            return f"n of {scale} changed when it was enlarged"
        if row["n"] and Fraction(*other["mean"]) != Fraction(*row["mean"]) * times:
            return f"the mean of {scale} did not grow with the scale"
        if row["n"] > 1 and Fraction(*other["variance"]) != Fraction(*row["variance"]) * times ** 2:
            return f"the variance of {scale} did not grow with the square of the scale"
    return None


def _grown(row, other, extra):
    """Kind 3. What people added to the statistics, with these scores shown, do to n, the total and the squares."""
    if not extra:
        return None if row == other else "the statistics changed though nobody was added"
    n, more = row["n"], len(extra)
    if other["n"] != n + more:
        return "n did not grow by the people added"
    added = _total(other) - _total(row)
    if not _rounds_to(added, extra):
        return "the total of the exact scores did not grow by the scores added"
    # "the sum of the squared differences from the mean, divided by `n - 1`"
    between = Fraction(n * more, n + more) * (Fraction(*row["mean"]) - added / more) ** 2 if n else 0
    inside = _squares(other) - _squares(row) - between
    if inside < 0 or more == 1 and inside:
        return "the variance does not fit the scores added"
    return None


# ---- helpers ----

def _rounds_to(total, shown):
    """Whether exact scores that are shown like this can have this total."""
    return sum(shown) - HALF * len(shown) <= total < sum(shown) + HALF * len(shown)


def _total(row):
    return row["n"] * Fraction(*row["mean"]) if row["n"] else Fraction(0)


def _squares(row):
    return (row["n"] - 1) * Fraction(*row["variance"]) if row["n"] > 1 else Fraction(0)


def _by_name(output):
    names = [row["scale"] for row in output["scales"]]
    people = {entry["person"]: (entry["flat"], dict(zip(names, entry["scores"]))) for entry in output["people"]}
    return people, {row["scale"]: row for row in output["scales"]}


def _shown(score):
    return None if score is None else score["score"]


def _sizes(data):
    return dict(Counter(item["scale"] for item in data["items"]))


def _valid(data, answer):
    return answer is not None and data["lowest"] <= answer <= data["highest"]


def _keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _fraction(value):
    return (type(value) is list and len(value) == 2 and all(type(part) is int for part in value) and value[1] > 0
            and gcd(*value) == 1)


def _copy(data):
    return {**data, "items": [dict(item) for item in data["items"]], "cuts": list(data["cuts"]),
            "sheets": [{"person": sheet["person"], "answers": list(sheet["answers"])} for sheet in data["sheets"]]}


def _insert(data, place, item, column):
    data["items"].insert(place, item)
    for sheet, answer in zip(data["sheets"], column):
        sheet["answers"].insert(place, answer)


def _new_name(rng, taken):
    while True:
        name = "".join(rng.choice(string.ascii_lowercase) for _ in range(6))
        if name not in taken:
            return name
