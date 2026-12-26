"""Targeted inputs for survey_scale: one allowed input per call, every choice made through rng."""
SCALES = ["trust", "calm", "zeal", "drive", "mood", "sleep"]
PEOPLE = ["ola", "ben", "zoe", "ada", "kim", "dan", "eve", "gus", "ivo", "cleo", "mia", "finn", "ned", "hana", "leo", "pia"]


def generate(rng):
    kind = rng.choices(["usual", "few", "large"], [82, 10, 8])[0]
    lowest = rng.choice([0, 1, 1, 2, 2, 3, 5])
    highest = min(10, lowest + rng.choice([1, 2, 3, 4, 4, 5, 6]))
    items = _items(rng, kind)
    count = len(items)
    max_missing = rng.choice([0, 1, 1, 1, 2, 2, 3, rng.randint(4, 40)])
    flat_from = rng.choice([1, count, max(1, count - 1), rng.randint(2, count), rng.randint(2, count)])
    data = {"lowest": lowest, "highest": highest, "items": items, "sheets": [],
            "max_missing": max_missing, "flat_from": flat_from, "cuts": []}
    people = rng.sample(PEOPLE, {"usual": rng.randint(4, 8), "few": rng.randint(0, 2), "large": rng.randint(10, 16)}[kind])
    sheets = data["sheets"]
    spared = rng.choice([max_missing or 1, max_missing + 1, max_missing + 1, None])
    for person in people:
        make = rng.choices([_mixed, _uniform, _turned, _by_scale], [70, 18, 6, 6])[0]
        answers = _mixed(rng, data, spared) if make is _mixed else make(rng, data)
        sheets.append({"person": person, "answers": answers})
    if people:
        for _ in range(rng.choice([0, 1, 2, 2, 3])):
            _repeat(rng, data)
    data["cuts"] = _cuts(rng, data)
    return data


def _items(rng, kind):
    names = rng.sample(SCALES, rng.choice([1, 2, 2, 3, 3]) if kind != "large" else rng.randint(3, 6))
    sizes = [rng.choice([1, 2, 3, 3, 4, 5]) if kind != "large" else rng.randint(2, 6) for _ in names]
    sizes[0] = max(sizes[0], 2)
    items = [{"scale": name, "reversed": rng.random() < 0.4} for name, size in zip(names, sizes) for _ in range(size)]
    if rng.random() < 0.85:
        rng.shuffle(items)
    return items


def _missing(rng, data):
    codes = [None, None, 99, data["highest"] + 1]
    if data["lowest"]:
        codes += [0, data["lowest"] - 1]
    return rng.choice(codes)


def _valid(rng, data):
    if rng.random() < 0.25:
        return rng.choice([data["lowest"], data["highest"]])
    return rng.randint(data["lowest"], data["highest"])


def _places(data):
    """{scale: numbers of its items}"""
    places = {}
    for i, item in enumerate(data["items"]):
        places.setdefault(item["scale"], []).append(i)
    return places


def _mixed(rng, data, spared):
    """Any answers, with a number of missing ones per scale around max_missing, but not `spared`."""
    answers = [_valid(rng, data) for _ in data["items"]]
    limit = data["max_missing"]
    for places in _places(data).values():
        gone = rng.choice([g for g in (0, 0, 0, 0, 1, limit, limit, limit + 1, len(places)) if g != spared])
        for i in rng.sample(places, min(gone, len(places))):
            answers[i] = _missing(rng, data)
    return answers


def _uniform(rng, data):
    """The same number everywhere, on about as many items as make a sheet flat."""
    count, value = len(data["items"]), _valid(rng, data)
    given = rng.choice([count, data["flat_from"], data["flat_from"], data["flat_from"] - 1, data["flat_from"] + 1])
    kept = set(rng.sample(range(count), max(0, min(count, given))))
    return [value if i in kept else _missing(rng, data) for i in range(count)]


def _turned(rng, data):
    """The same item score everywhere, from different answers."""
    value = _valid(rng, data)
    return [data["lowest"] + data["highest"] - value if item["reversed"] else value for item in data["items"]]


def _by_scale(rng, data):
    """The same number within each scale."""
    value = {name: _valid(rng, data) for name in _places(data)}
    return [value[item["scale"]] for item in data["items"]]


def _repeat(rng, data):
    """One more sheet of somebody, with about as many valid answers as a sheet they have."""
    sheets, count = data["sheets"], len(data["items"])
    model = rng.choice(sheets)
    given = sum(a is not None and data["lowest"] <= a <= data["highest"] for a in model["answers"])
    given = max(0, min(count, given + rng.choice([0, 0, 0, -1, -1, 1])))
    kept = set(rng.sample(range(count), given))
    answers = [_valid(rng, data) if i in kept else _missing(rng, data) for i in range(count)]
    sheets.insert(rng.randint(0, len(sheets)), {"person": model["person"], "answers": answers})


def _cuts(rng, data):
    """Mostly numbers that scores fall on or next to."""
    low, high, cuts = data["lowest"], data["highest"], set()
    places = list(_places(data).values())
    for _ in range(rng.choice([0, 1, 2, 3, 4, 5])):
        size = rng.choice(places)
        if data["sheets"] and rng.random() < 0.8:
            answers = rng.choice(data["sheets"])["answers"]
            got = [low + high - answers[i] if data["items"][i]["reversed"] else answers[i]
                   for i in size if answers[i] is not None and low <= answers[i] <= high]
            total = sum(got) * len(size) // len(got) if got else 0
            cuts.add(max(0, total + rng.choice([0, 0, 0, 1, -1])))
        else:
            cuts.add(rng.randint(low * len(size), high * len(size)))
    if rng.random() < 0.05:
        cuts |= {0, 400}
    return sorted(cuts)
