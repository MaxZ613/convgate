"""Inputs aimed at the rules of the spec: range ends and codes, limits met exactly, tied sheets, flat sheets, halves, cuts."""
from fractions import Fraction
from math import floor

SCALES = ["trust", "calm", "mood", "drive", "zeal", "focus"]
PEOPLE = ["ada", "ben", "cleo", "dan", "eve", "finn", "gus", "hana", "ivo", "june", "kim", "leo", "mia", "ned", "ola", "pia"]


def generate(rng):
    kind = rng.random()
    if kind < 0.04:
        return _input(rng, sizes=[rng.randint(8, 14) for _ in range(rng.randint(1, 3))][:3], persons=16, copies=6)
    if kind < 0.10:
        return _input(rng, sizes=[rng.randint(1, 4) for _ in range(rng.randint(1, 3))], persons=rng.randint(0, 2), copies=2)
    sizes = [rng.choice([3, 5, 5, 7]), rng.choice([2, 3, 4, 6]), rng.choice([1, 1, 2, 3])]
    if rng.random() < 0.15:
        sizes.pop()
    return _input(rng, sizes, persons=rng.randint(7, 11), copies=3)


def _input(rng, sizes, persons, copies):
    while sum(sizes) > 40:
        sizes[sizes.index(max(sizes))] -= 1
    lowest = rng.choice([0, 0, 1, 1, 1, 2, 3, 4])
    highest = min(10, lowest + rng.choice([3, 4, 5, 6, 6, 9]))
    if rng.random() < 0.03:
        lowest, highest = rng.choice([(0, 1), (9, 10), (0, 10)])
    names = rng.sample(SCALES, len(sizes))
    items = [{"scale": name, "reversed": rng.random() < 0.4} for name, size in zip(names, sizes) for _ in range(size)]
    rng.shuffle(items)
    count = len(items)
    data = {"lowest": lowest, "highest": highest, "items": items, "sheets": [],
            "max_missing": rng.choice([0, 1, 1, 2, 2, 2, 3]),
            "flat_from": rng.choice([max(1, count - rng.randint(0, 3)), rng.randint(1, count), max(1, count - 2)]),
            "cuts": []}
    if rng.random() < 0.03:
        data["max_missing"], data["flat_from"] = rng.choice([(40, 40), (40, 1), (0, 40)])

    # Each person's sheets are made in order; the sheets of different persons are then mixed.
    piles = []
    for number, person in enumerate(rng.sample(PEOPLE, persons)):
        if number in (0, 1):
            answers = _flat(rng, data, min(count, data["flat_from"] + number * rng.randint(0, 1)))
        elif number == 2:
            answers = _flat(rng, data, max(0, data["flat_from"] - 1))
        elif number == 3:
            answers = _level(rng, data)
        else:
            answers = _gaps(rng, data)
        pile = [answers]
        if persons - number <= copies or number == 0 and rng.random() < 0.3:
            valid = _count(data, answers)
            pile = [_with(rng, data, valid), answers, _with(rng, data, max(0, valid - rng.randint(1, 2)))]
            if rng.random() < 0.3:
                pile.pop(rng.randrange(3))
        piles.append([{"person": person, "answers": sheet} for sheet in pile])
    rng.shuffle(piles)
    order = [i for i, pile in enumerate(piles) for _ in pile]
    rng.shuffle(order)
    data["sheets"] = [piles[i].pop(0) for i in order]
    data["cuts"] = _cuts(rng, data)
    return data


def _valid(data, answer):
    return answer is not None and data["lowest"] <= answer <= data["highest"]


def _count(data, answers):
    return sum(_valid(data, answer) for answer in answers)


def _missing(rng, data):
    codes = [None, 99, data["highest"] + 1]
    if data["lowest"]:
        codes += [data["lowest"] - 1, 0]
    return rng.choice(codes)


def _answer(rng, data):
    low, high = data["lowest"], data["highest"]
    return rng.choice([low, high]) if rng.random() < 0.3 else rng.randint(low, high)


def _with(rng, data, valid):
    """A sheet with this many valid answers."""
    count = len(data["items"])
    kept = set(rng.sample(range(count), min(count, valid)))
    return [_answer(rng, data) if i in kept else _missing(rng, data) for i in range(count)]


def _flat(rng, data, valid):
    count, answer = len(data["items"]), _answer(rng, data)
    kept = set(rng.sample(range(count), min(count, valid)))
    return [answer if i in kept else _missing(rng, data) for i in range(count)]


def _level(rng, data):
    """The same item score everywhere."""
    score = _answer(rng, data)
    return [data["lowest"] + data["highest"] - score if item["reversed"] else score for item in data["items"]]


def _gaps(rng, data):
    """In each scale no missing answer, as many as the limit allows, one more, or all."""
    answers = [_answer(rng, data) for _ in data["items"]]
    limit = data["max_missing"]
    for scale in sorted({item["scale"] for item in data["items"]}):
        places = [i for i, item in enumerate(data["items"]) if item["scale"] == scale]
        gaps = rng.choice([0, 1, limit, limit, limit, limit + 1, len(places)])
        if gaps > limit and rng.random() < 0.4:
            gaps = limit
        for i in rng.sample(places, min(gaps, len(places))):
            answers[i] = _missing(rng, data)
    return answers


def _cuts(rng, data):
    """Some cuts on scores that sheets come to, some next to them."""
    low, high = data["lowest"], data["highest"]
    if rng.random() < 0.05:
        return []
    near = set()
    for sheet in data["sheets"]:
        for scale in {item["scale"]: 0 for item in data["items"]}:
            pairs = [(item, a) for item, a in zip(data["items"], sheet["answers"]) if item["scale"] == scale]
            points = [low + high - a if item["reversed"] else a for item, a in pairs if _valid(data, a)]
            if points:
                near.add(floor(Fraction(sum(points) * len(pairs), len(points)) + Fraction(1, 2)))
    near = sorted(near) or [low, high]
    cuts = {rng.choice(near) for _ in range(rng.randint(2, 5))} | {max(0, rng.choice(near) - 1)}
    return sorted(cuts)
