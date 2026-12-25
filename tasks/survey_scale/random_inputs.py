"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at repeated sheets, flat sheets or scores on a cut, on purpose. Don't tune it to catch more.
"""
SCALES = ["calm", "drive", "trust"]
PEOPLE = ["ada", "ben", "cleo", "dan", "eve", "finn", "gus", "hana", "ivo", "june", "kim", "leo", "mia", "ned", "ola", "pia"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    lowest = rng.randint(0, 1)
    highest = rng.randint(4, 7)
    items = [{"scale": rng.choice(SCALES), "reversed": rng.random() < 0.3} for _ in range(rng.randint(3, 15))]
    return {
        "lowest": lowest,
        "highest": highest,
        "items": items,
        "sheets": [_sheet(rng, lowest, highest, len(items)) for _ in range(rng.randint(0, 20))],
        "max_missing": rng.randint(0, 3),
        "flat_from": rng.randint(2, 10),
        "cuts": sorted(rng.sample(range(5, 60), rng.randint(0, 4))),
    }


def _sheet(rng, lowest, highest, count):
    return {"person": rng.choice(PEOPLE), "answers": [_answer(rng, lowest, highest) for _ in range(count)]}


def _answer(rng, lowest, highest):
    if rng.random() < 0.1:
        return rng.choice([None, 99])
    return rng.randint(lowest, highest)
