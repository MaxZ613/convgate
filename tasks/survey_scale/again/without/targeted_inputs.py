"""Allowed inputs for survey_scale: one call gives one input, every choice made through rng."""
import string


def generate(rng):
    """One input. `rng` is a random.Random."""
    shape = rng.random()
    lowest, highest = _range(rng)
    names = _names(rng, rng.choice([2, 2, 3, 3, 1]))
    if shape < 0.04:  # a long questionnaire
        sizes = [rng.randint(8, 13) for _ in names]
    else:
        sizes = [rng.choice([1, 2, 3, 3, 3, 4, 5, 5, 6]) for _ in names]
    order = [name for name, size in zip(names, sizes) for _ in range(size)]
    rng.shuffle(order)
    items = [{"scale": name, "reversed": rng.random() < 0.4} for name in order]
    count = len(items)
    max_missing = rng.choice([0, 1, 1, 1, 1, 2, 2, 2, 3, 3, rng.randint(4, 40)])
    flat_from = max(1, count - rng.choice([0, 1, 1, 2, 2, 3])) if rng.random() < 0.9 else rng.choice([1, 2, 40])
    info = (lowest, highest, items, max_missing, flat_from)

    if shape < 0.10:
        persons = rng.randint(0, 2)
    elif shape > 0.96:
        persons = rng.randint(15, 25)
    else:
        persons = rng.randint(6, 9)
    people = _names(rng, persons)
    kinds = [_even, _mirrored, _limit, _limit, _full]
    rest = [rng.choice([_limit, _limit, _full, _even, _mirrored]) for _ in people]
    if persons >= 5:
        rest[:5] = kinds
    sheets = [{"person": person, "answers": kind(rng, info)} for person, kind in zip(people, rest)]
    rng.shuffle(sheets)
    for person in rng.sample(people, min(len(people), rng.randint(2, 4))):
        _repeat(rng, info, sheets, person)
    return {"lowest": lowest, "highest": highest, "items": items, "sheets": sheets, "max_missing": max_missing,
            "flat_from": flat_from, "cuts": _cuts(rng, info, sheets)}


def _range(rng):
    lowest = rng.choice([0, 1, 1, 1, 2, 2, 3])
    highest = rng.randint(lowest + 3, min(10, lowest + 7))
    if (lowest + highest) % 2 == 0 and rng.random() < 0.5:
        highest += 1 if highest < 10 else -1
    if rng.random() < 0.04:
        lowest = rng.randint(0, 9)
        highest = lowest + 1
    return lowest, highest


def _names(rng, count):
    found = []
    while len(found) < count:
        name = "".join(rng.choice(string.ascii_lowercase) for _ in range(rng.randint(1, 5)))
        if name not in found:
            found.append(name)
    return found


def _answer(rng, info):
    lowest, highest = info[:2]
    return rng.choice([lowest, highest]) if rng.random() < 0.25 else rng.randint(lowest, highest)


def _gap(rng, info):
    """A missing answer."""
    lowest, highest = info[:2]
    codes = [None, None, 99, highest + 1, highest + 1]
    if lowest:
        codes += [0, lowest - 1]
    return rng.choice(codes)


def _full(rng, info):
    return [_answer(rng, info) for _ in info[2]]


def _limit(rng, info):
    """About as many missing answers in a scale as are allowed."""
    items, max_missing = info[2], info[3]
    answers = _full(rng, info)
    for name in dict.fromkeys(item["scale"] for item in items):
        places = [i for i, item in enumerate(items) if item["scale"] == name]
        size = len(places)
        missing = rng.choices([0, max_missing, max_missing + 1, size, size - 1, 1], [30, 35, 12, 8, 5, 10])[0]
        for i in rng.sample(places, min(size, missing)):
            answers[i] = _gap(rng, info)
    return answers


def _thin(rng, info, answers):
    """Leaves about flat_from valid answers."""
    keep = info[4] + rng.choice([-1, 0, 0, 0, 1])
    for i in rng.sample(range(len(answers)), min(len(answers), max(0, len(answers) - keep))):
        answers[i] = _gap(rng, info)
    return answers


def _even(rng, info):
    """The same number everywhere, as given."""
    return _thin(rng, info, [_answer(rng, info)] * len(info[2]))


def _mirrored(rng, info):
    """The same item score everywhere."""
    lowest, highest, items = info[:3]
    value = _answer(rng, info)
    return _thin(rng, info, [lowest + highest - value if item["reversed"] else value for item in items])


def _valid(info, answers):
    return [i for i, answer in enumerate(answers) if answer is not None and info[0] <= answer <= info[1]]


def _repeat(rng, info, sheets, person):
    """One or two more sheets for the person, with about as many valid answers as the first."""
    first = next(sheet for sheet in sheets if sheet["person"] == person)
    known = len(_valid(info, first["answers"]))
    for _ in range(rng.choice([1, 1, 2])):
        count = len(info[2])
        keep = min(count, max(0, known + rng.choice([-1, -1, 0, 0, 0, 1])))
        answers = _full(rng, info) if rng.random() < 0.8 else _even(rng, info)
        for i in rng.sample(range(count), count - keep):
            answers[i] = _gap(rng, info)
        sheets.insert(rng.randint(0, len(sheets)), {"person": person, "answers": answers})


def _cuts(rng, info, sheets):
    """Limits between bands, some of them at the total of a scale without missing answers."""
    lowest, highest, items = info[:3]
    wanted = rng.choice([0, 1, 2, 3, 3, 4, 4, 5]) if rng.random() < 0.95 else 10
    cuts = set()
    totals = []
    for sheet in sheets:
        valid = set(_valid(info, sheet["answers"]))
        for name in dict.fromkeys(item["scale"] for item in items):
            places = [i for i, item in enumerate(items) if item["scale"] == name]
            if valid.issuperset(places):
                totals.append(sum(lowest + highest - sheet["answers"][i] if items[i]["reversed"] else sheet["answers"][i]
                                  for i in places))
    top = max(12, min(400, highest * len(items) // 2))
    while len(cuts) < wanted:
        cuts.add(rng.choice(totals) if totals and rng.random() < 0.5 else rng.randint(0, top))
    return sorted(cuts)
