"""Small surveys in which the number of missing answers lies at max_missing, sheets are flat or nearly so, scores come out at
halves and at cuts, and persons have several sheets with equal or nearly equal numbers of valid answers."""


def generate(rng):
    lowest = rng.choice([0, 1, 1, 1, 2, 5])
    highest = rng.choice([lowest + 1, lowest + 2, lowest + 4, lowest + 4, 10, 10])
    highest = min(10, highest)
    names = rng.sample(["mood", "calm", "zest", "a", "trust"], rng.choice([1, 2, 2, 3, 3]))
    sizes = {name: rng.choice([1, 2, 3, 3, 4, 5, 5, 7]) for name in names}
    turned = rng.choice([0, 0.3, 0.5])
    items = [{"scale": name, "reversed": rng.random() < turned} for name in names for _ in range(sizes[name])]
    if rng.random() < 0.7:
        rng.shuffle(items)
    total = len(items)
    limit = rng.choice([0, 1, 1, 2, 2, 3])
    flat_from = max(1, min(40, rng.choice([1, 2, 3, total // 2, total - 2, total - 1, total, total, total + 1])))
    where = {name: [i for i, item in enumerate(items) if item["scale"] == name] for name in names}

    def missing():
        codes = [highest + 1, 99, 11 if highest < 11 else 98] + ([lowest - 1, 0] if lowest else [])
        return rng.choice([None, None, *codes])

    def filled():
        style, level = rng.random(), rng.randint(lowest, highest)
        if style < 0.2:  # one number throughout
            answers = [level] * total
        elif style < 0.3:  # one score throughout, so not one number if an item is reversed
            answers = [lowest + highest - level if item["reversed"] else level for item in items]
        elif style < 0.4:  # one number but for a single answer
            answers = [level] * total
            answers[rng.randrange(total)] = rng.choice([lowest, highest])
        else:
            answers = [rng.randint(lowest, highest) for _ in items]
        for name in names:
            gaps = rng.choice([0, 0, limit, limit, limit + 1, 1, 2, sizes[name], sizes[name] - 1])
            for i in rng.sample(where[name], min(gaps, sizes[name])):
                answers[i] = missing()
        return answers

    sheets = []
    for person in rng.sample(["ann", "bob", "cyd", "dee", "eli", "fay", "gus", "hal"], rng.choice([1, 2, 3, 4, 5, 6, 8])):
        answers = filled()
        sheets.append({"person": person, "answers": answers})
        for _ in range(rng.choice([0, 0, 0, 1, 1, 2])):
            other = filled()
            if rng.random() < 0.6:  # as many valid answers as the first sheet, or one fewer or more
                other = [None if a is None or not lowest <= a <= highest else rng.randint(lowest, highest) for a in answers]
                rng.shuffle(other)
                if rng.random() < 0.5:
                    i = rng.randrange(total)
                    other[i] = None if other[i] is not None else rng.randint(lowest, highest)
            sheets.append({"person": person, "answers": other})
    rng.shuffle(sheets)

    # Cuts at scores that occur, rounded either way, for one scale after another
    cuts = set()
    for _ in range(rng.choice([0, 2, 4, 6, 8, 10])):
        i = rng.randrange(max(1, len(sheets)))
        name = rng.choice(names)
        own = [a for k, a in enumerate(sheets[i]["answers"]) if k in where[name] and a is not None and lowest <= a <= highest]
        points = sum(own) if rng.random() < 0.7 else (lowest + highest) * len(own) - sum(own)
        if own:
            cuts.add(points * sizes[name] // len(own) + rng.choice([0, 0, 1]))
        else:
            cuts.add(rng.choice([0, sizes[name] * lowest, sizes[name] * highest, 400]))
    return {"lowest": lowest, "highest": highest, "items": items, "sheets": sheets, "max_missing": limit,
            "flat_from": flat_from, "cuts": sorted(cuts)}
