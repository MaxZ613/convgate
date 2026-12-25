"""The edge grader's inputs: what a careful tester takes from spec.md. See docs/briefs/s3b-before-the-bugs.md.

Edges:
- ends: valid answers equal to `lowest` and to `highest`
- zero: a valid answer of 0
- below: an answer one below `lowest`
- above: an answer one above `highest`
- missing-equal: exactly `max_missing` missing answers in a scale, and some valid ones
- missing-over: one more than that
- missing-all: a scale without a valid answer, although `max_missing` would allow it
- missing-reversed: a missing answer in a scale with reversed and other items, replaced by the mean
- half-even: an exact score halfway between an even number and the next one
- half-odd: an exact score halfway between an odd number and the next one
- cut-equal: a score shown that is equal to a cut
- cut-over: a score shown one above a cut
- cut-rounded: a cut that the exact score and the score shown are on different sides of, or that is hit only by rounding
- sheets-more: a person whose earlier sheet has more valid answers than the last one
- sheets-equal: a person with several sheets that share the most valid answers
- sheets-codes: a person whose sheets are in another order by answers filled in than by valid ones
- sheets-place: a person whose used sheet is not the first one, with somebody else's sheet in between
- flat-equal: a flat sheet with exactly `flat_from` valid answers
- flat-below: equal answers, but one fewer than `flat_from`
- flat-missing: a flat sheet with missing answers
- flat-reversed: a flat sheet for a questionnaire with reversed and other items
- flat-scores: equal item scores from different answers, which is not flat
- flat-unused: a person with a flat sheet and one that is not
- flat-null: a person with a flat sheet and no score on a scale
- n-none: nobody counts on a scale although somebody has a score on it
- n-one: one person counts on a scale
- n-two: two people count on a scale
- variance-zero: several people with the same exact score
- mean-replaced: a mean over exact scores that are not whole
- one-item: a scale of one item
- mixed-items: a scale whose items don't stand next to each other
- scale-order: scales that first appear in another order than the alphabet's
- no-sheets: `sheets` is empty
- no-cuts: `cuts` is empty
- large: 30 or more items
"""

RANGES = [(1, 5), (1, 5), (0, 4), (0, 1), (2, 7), (0, 10), (9, 10), (1, 2)]
SCALES = ["trust", "calm", "drive", "a"]
PEOPLE = ["mia", "ada", "zed", "ben", "a", "maximilianus", "cleo"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    lowest, highest = rng.choice(RANGES)
    large = rng.random() < 0.05
    items = _items(rng, large)
    max_missing = rng.choice([0, 1, 1, 1, 2, 40])
    count = len(items)
    flat_from = max(1, min(40, rng.choice([1, 2, count - 1, count - 1, count, count + 1])))
    people = [a + b for a in "abcdef" for b in "xyz"] if large else rng.sample(PEOPLE, rng.choice([1, 2, 2, 3, 4, 5]))
    sheets = []
    for person in people:
        first = _answers(rng, items, lowest, highest, max_missing, flat_from)
        sheets.append({"person": person, "answers": first})
        if rng.random() < 0.35:
            sheets.append({"person": person, "answers": _again(rng, first, lowest, highest)})
        if rng.random() < 0.15:
            sheets.append({"person": person, "answers": _answers(rng, items, lowest, highest, max_missing, flat_from)})
    rng.shuffle(sheets)
    if rng.random() < 0.05:
        sheets = []
    size = sum(item["scale"] == items[0]["scale"] for item in items)
    near = range(size * lowest, min(size * highest, 400) + 1)  # the scores possible on the first scale
    cuts = rng.sample(near, min(len(near), rng.choice([0, 1, 3, 6, 10])))
    return {
        "lowest": lowest,
        "highest": highest,
        "items": items,
        "sheets": sheets,
        "max_missing": max_missing,
        "flat_from": flat_from,
        "cuts": sorted(cuts),
    }


def _items(rng, large):
    scales = rng.sample(SCALES, rng.choice([1, 2, 2, 3]))
    sizes = [rng.randint(12, 13) if large else rng.choice([1, 2, 3, 3, 4, 5]) for _ in scales]
    if large:
        scales, sizes = scales[:1] + ["b", "c"], [13, 12, 12]
    names = [scale for scale, size in zip(scales, sizes) for _ in range(size)]
    if rng.random() < 0.6:
        rng.shuffle(names)
    share = rng.choice([0, 0.3, 0.5, 1])
    return [{"scale": name, "reversed": rng.random() < share} for name in names]


def _answers(rng, items, lowest, highest, max_missing, flat_from):
    """One entry per item: ordinary answers, the same one everywhere, or the same score everywhere."""
    kind, value = rng.random(), rng.randint(lowest, highest)
    if kind < 0.25:
        answers = [value] * len(items)
        if rng.random() < 0.7:  # leave as many as a flat sheet needs, or one fewer
            keep = max(0, min(len(items), flat_from - rng.choice([0, 0, 1])))
            for index in rng.sample(range(len(items)), len(items) - keep):
                answers[index] = _missing(rng, lowest, highest)
        return answers
    if kind < 0.35:
        return [lowest + highest - value if item["reversed"] else value for item in items]
    ends = rng.random() < 0.3
    answers = [rng.choice([lowest, highest]) if ends else rng.randint(lowest, highest) for _ in items]
    for scale in dict.fromkeys(item["scale"] for item in items):
        places = [index for index, item in enumerate(items) if item["scale"] == scale]
        count = rng.choice([0, 0, 1, 1, max_missing, max_missing + 1, len(places)])
        for index in rng.sample(places, min(count, len(places))):
            answers[index] = _missing(rng, lowest, highest)
    return answers


def _again(rng, answers, lowest, highest):
    """Another sheet with as many valid answers, one more or one fewer."""
    answers = [rng.randint(lowest, highest) if _valid(answer, lowest, highest) else answer for answer in answers]
    if rng.random() < 0.3:  # every item filled in, but with a code wherever the first sheet has nothing, and once more
        answers = [highest + 1 if answer is None else answer for answer in answers]
        answers[rng.randrange(len(answers))] = 99
        return answers
    index = rng.randrange(len(answers))
    answers[index] = rng.choice([answers[index], answers[index], _missing(rng, lowest, highest), lowest])
    return answers


def _valid(answer, lowest, highest):
    return answer is not None and lowest <= answer <= highest


def _missing(rng, lowest, highest):
    return rng.choice([None, None, 99, highest + 1, max(lowest - 1, 0) if lowest else None])
