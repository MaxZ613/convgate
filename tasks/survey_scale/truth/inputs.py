"""Truth inputs: mostly few items and few people, close to the limits. No grader sees them."""


def generate(rng):
    """One input. `rng` is a random.Random."""
    kinds = [_mixed] * 4 + [_repeats] * 3 + [_flat] * 3 + [_limits] * 3
    return rng.choice([_extreme] if rng.random() < 0.02 else kinds)(rng)


def _items(rng, count, scales, turned=0.4):
    return [{"scale": rng.choice(scales), "reversed": rng.random() < turned} for _ in range(count)]


def _answers(rng, low, high, count, missing=0.15):
    """Missing answers are empty or lie outside the range, often just outside it."""
    codes = [None, None, high + 1, 9, 99] + [low - 1] * (low > 0)
    codes = [code for code in codes if code is None or not low <= code <= high]
    return [rng.choice(codes) if rng.random() < missing else rng.randint(low, high) for _ in range(count)]


def _range(rng):
    low = rng.choice([0, 1, 1, 2, 3])
    return low, low + rng.choice([1, 2, 4, 6])


def _input(rng, low, high, items, sheets, **fields):
    sizes = [sum(item["scale"] == scale for item in items) for scale in {item["scale"] for item in items}]
    top = high * max(sizes) + 2
    data = {
        "lowest": low, "highest": high, "items": items, "sheets": sheets, "max_missing": rng.choice([0, 1, 1, 2, 3]),
        "flat_from": rng.randint(1, len(items) + 1), "cuts": sorted(rng.sample(range(top), rng.randint(0, min(top, 5)))),
    }
    return data | fields


def _mixed(rng):
    """A bit of everything."""
    low, high = _range(rng)
    items = _items(rng, rng.randint(1, 9), ["mood", "sleep", "focus"][: rng.randint(1, 3)])
    names = "abcdefgh"[: rng.randint(1, 8)]
    sheets = [{"person": rng.choice(names), "answers": _answers(rng, low, high, len(items))}
              for _ in range(rng.randint(0, 9))]
    return _input(rng, low, high, items, sheets)


def _repeats(rng):
    """Two to four sheets for most people, in mixed order, often with equally many valid answers."""
    low, high = _range(rng)
    items = _items(rng, rng.randint(2, 6), ["b", "a"])
    sheets = []
    for person in rng.sample(["ann", "bob", "cat", "deb"], rng.randint(1, 4)):
        missing = rng.choice([0, 0.2, 0.4])
        sheets += [{"person": person, "answers": _answers(rng, low, high, len(items), missing)}
                   for _ in range(rng.randint(1, 4))]
    rng.shuffle(sheets)
    return _input(rng, low, high, items, sheets, max_missing=rng.randint(1, 4))


def _flat(rng):
    """Sheets that are flat as given, sheets that are flat after reversing, and ones that fall just short."""
    low, high = _range(rng)
    items = _items(rng, rng.randint(2, 7), ["x", "y"][: rng.randint(1, 2)], 0.5)
    enough, sheets = rng.randint(1, len(items)), []
    for i in range(rng.randint(2, 7)):
        kind, value = rng.choice(["given", "given", "turned", "nearly", "free"]), rng.randint(low, high)
        answers = [low + high - value if kind == "turned" and item["reversed"] else value for item in items]
        if kind == "nearly":
            answers[rng.randrange(len(items))] = rng.randint(low, high)
        if kind == "free":
            answers = _answers(rng, low, high, len(items))
        else:
            for place in rng.sample(range(len(items)), rng.choice([0, 0, len(items) - enough, len(items) - enough + 1])):
                answers[place] = rng.choice([None, high + 1])
        sheets.append({"person": "abcdefg"[i], "answers": answers})
    return _input(rng, low, high, items, sheets, flat_from=enough, max_missing=rng.randint(0, len(items)))


def _limits(rng):
    """As many missing answers as allowed or one more, scores that end on a half, and cuts on the scores."""
    low, high = _range(rng)
    size, allowed = rng.choice([3, 5, 6, 9]), rng.randint(1, 3)
    items = _items(rng, size, ["pain"], rng.choice([0, 0.4])) + _items(rng, rng.randint(0, 3), ["energy"])
    sheets = []
    for i in range(rng.randint(1, 6)):
        answers = _answers(rng, low, high, len(items), 0)
        for place in rng.sample(range(size), min(size, max(0, allowed + rng.choice([-1, 0, 0, 1])))):
            answers[place] = rng.choice([None, None, high + 1])
        sheets.append({"person": "abcdef"[i], "answers": answers})
    middle = (low + high) * size // 2
    around = [cut for cut in range(middle - 4, middle + 5) if cut >= 0]
    return _input(rng, low, high, items, sheets, max_missing=allowed, flat_from=len(items),
                  cuts=sorted(rng.sample(around, rng.randint(1, min(5, len(around))))))


def _extreme(rng):
    """The biggest sizes the spec allows, one item, and sheets without any valid answer."""
    count, low = rng.choice([1, 40]), rng.choice([0, 9])
    items = _items(rng, count, ["one"] if rng.random() < 0.5 else [f"scale{'abcdefg'[i]}" for i in range(7)])
    items = [item | {"scale": item["scale"][:12]} for item in items]
    names = [a + b for a in "abcdefghij" for b in "abcdefghij"]
    missing = rng.choice([0, 0.3, 1])
    sheets = [{"person": name, "answers": _answers(rng, low, 10, count, missing)} for name in names[: rng.choice([2, 100])]]
    return _input(rng, low, 10, items, sheets, max_missing=rng.choice([0, 20, 40]), flat_from=rng.choice([1, 40]),
                  cuts=[0, 100, 200, 399, 400])


# Added on 2026-12-29 for the gap in docs/truth-gaps.md. Nothing above uses it.

def _half(rng):
    """A long scale with missing answers and a score on an exact half, often with a cut just below the score shown."""
    way = rng.choice([None, None, None, None, "mean", "mean", "scale", "loop"])
    while True:
        low, high = rng.choice([_range(rng), (0, 10), (1, 5), (1, 7)])
        size = rng.randint(9, 14) if rng.random() < 0.2 else rng.randint(15, 40)
        valid = rng.randint(2, size - 1)
        total = rng.randint(valid * low, valid * high)
        if 2 * total * size % valid or 2 * total * size // valid % 2 == 0:
            continue
        if not way or _float_score(total, valid, size, way) < total * size / valid:
            break
    items = _items(rng, size, ["mood"], rng.choice([0, 0.4])) + _items(rng, rng.randint(0, min(6, 40 - size)), ["sleep", "focus"])
    rng.shuffle(items)
    places = [i for i, item in enumerate(items) if item["scale"] == "mood"]
    codes = [None, None, high + 1, 99]
    sheets = [{"person": name, "answers": _answers(rng, low, high, len(items), rng.choice([0, 0.2, 0.5]))}
              for name in rng.sample(["ann", "bob", "cat", "deb", "eve"], rng.choice([1, 1, 2, 5]))]
    scores = [low] * valid
    while sum(scores) < total:
        scores[rng.choice([i for i, score in enumerate(scores) if score < high])] += 1
    scores += [None] * (size - valid)
    rng.shuffle(scores)
    for place, score in zip(places, scores):
        turned = items[place]["reversed"]
        sheets[0]["answers"][place] = rng.choice(codes) if score is None else low + high - score if turned else score
    rng.shuffle(sheets)
    if rng.random() < 0.2:
        sheets.insert(0, {"person": sheets[-1]["person"], "answers": [None] * len(items)})
    shown = (2 * total * size + valid) // (2 * valid)
    cuts = {shown - 1} if rng.random() < 0.6 else set()
    cuts |= {min(400, max(0, shown + rng.randint(-9, 9))) for _ in range(rng.randint(0, 4))}
    return _input(rng, low, high, items, sheets, max_missing=rng.randint(size - valid, 40), cuts=sorted(cuts))


def _float_score(total, valid, size, way):
    """The score by one of the common float formulas."""
    if way == "mean":
        return total / valid * size
    if way == "scale":
        return size / valid * total
    score = total
    for _ in range(size - valid):
        score += total / valid
    return score


GAPS = [("half_score", 150, _half)]
