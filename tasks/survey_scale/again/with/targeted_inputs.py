"""Targeted inputs: a few people with several sheets each, gaps near the limits, flat and nearly flat sheets, many cuts."""
SCALES = ["trust", "calm", "zeal", "drive", "mood", "a", "sleep", "bcdefghijklm"]
PEOPLE = ["pia", "ada", "zoe", "ben", "mia", "cleo", "x", "dan", "abcdefghijkl", "eve", "gus", "kim"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    size = rng.random()
    if size < 0.03:
        return _build(rng, rng.randint(25, 40), rng.randint(4, 8), rng.randint(30, 100))
    if size < 0.06:
        return _build(rng, rng.randint(1, 3), 1, rng.randint(0, 2))
    return _build(rng, rng.randint(6, 13), rng.choice([2, 2, 3, 3, 4]), rng.randint(6, 13))


def _build(rng, count, scales, sheets):
    lowest = rng.choice([0, 0, 1, 1, 1, 2, 3, 5, 7])
    highest = rng.randint(min(10, lowest + rng.choice([1, 3, 4])), min(10, lowest + 7))
    names = rng.sample(SCALES, scales)
    chosen = [names[i] if i < scales else rng.choice(names) for i in range(count)]
    rng.shuffle(chosen)
    items = [{"scale": name, "reversed": rng.random() < 0.4} for name in chosen]
    data = {
        "lowest": lowest,
        "highest": highest,
        "items": items,
        "sheets": [],
        "max_missing": rng.choice([0, 1, 1, 1, 2, 2, 3]),
        "flat_from": rng.randint(max(1, count - 4), count) if rng.random() < 0.8 else rng.randint(1, min(40, count + 1)),
        "cuts": [],
    }
    people = rng.sample(PEOPLE, min(len(PEOPLE), max(1, sheets * 2 // 3)))
    for i in range(sheets):
        person = people[i] if i < len(people) else rng.choice(people)
        data["sheets"].append({"person": person, "answers": _answers(rng, data)})
    rng.shuffle(data["sheets"])
    data["cuts"] = _cuts(rng, data)
    return data


def _answers(rng, data):
    """The answers of one sheet, of one of a few kinds."""
    low, high, items = data["lowest"], data["highest"], data["items"]
    value, kind = rng.randint(low, high), rng.random()
    if kind < 0.25:  # one number everywhere, with about flat_from valid answers
        answers = [value] * len(items)
        _blank(rng, data, answers, len(items) - data["flat_from"] + rng.choice([0, 0, 0, 1, -1]))
    elif kind < 0.33:  # one item score everywhere
        answers = [low + high - value if item["reversed"] else value for item in items]
    elif kind < 0.38:  # one number but for one item
        answers = [value] * len(items)
        answers[rng.randrange(len(items))] = rng.randint(low, high)
    else:
        answers = [rng.randint(low, high) for _ in items]
        if rng.random() < 0.7:  # gaps in one scale, about as many as the limit
            name = rng.choice(items)["scale"]
            places = [i for i, item in enumerate(items) if item["scale"] == name]
            gaps = min(len(places), max(0, data["max_missing"] + rng.choice([0, 0, 0, 1, -1])))
            for i in rng.sample(places, gaps):
                answers[i] = _missing(rng, low, high)
        if rng.random() < 0.4:
            _blank(rng, data, answers, rng.randint(1, 2))
    return answers


def _blank(rng, data, answers, gaps):
    for i in rng.sample(range(len(answers)), min(len(answers), max(0, gaps))):
        answers[i] = _missing(rng, data["lowest"], data["highest"])


def _missing(rng, low, high):
    return rng.choice([None, None, 99, high + 1] + ([low - 1, 0] if low else []))


def _cuts(rng, data):
    """Mostly many cuts, within the range the scores can have."""
    if rng.random() < 0.05:
        return []
    names = [item["scale"] for item in data["items"]]
    sizes = [names.count(name) for name in set(names)]
    bottom, top = min(sizes) * data["lowest"], min(400, max(sizes) * data["highest"])
    middle = range(bottom, top + 1)
    return sorted(rng.sample(middle, min(len(middle), rng.choice([3, 6, 9, 9, 9, 10]))))
