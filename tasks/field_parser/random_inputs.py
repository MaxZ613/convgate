"""The graders' random inputs: plain settings files, written from spec.md before any solution existed.

Nothing here aims at odd places for quotes, comments or backslashes, on purpose. Don't tune it to catch more.
"""

NAMES = ["main", "tray", "Office", "scan-1", "net.lan"]
KEYS = ["paper", "size", "Color", "label", "user_name", "mode", "speed"]
WORDS = ["a4", "letter", "red", "blue", "slow", "fast", "10", "250", "north side", "x-large", "C:\\tmp"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    return {"text": "\n".join(_line(rng) for _ in range(rng.randint(0, 25)))}


def _line(rng):
    kind = rng.random()
    if kind < 0.08:
        return ""
    if kind < 0.16:
        return "# " + rng.choice(WORDS)
    if kind < 0.32:
        return f"[{rng.choice(NAMES)}]"
    if kind < 0.36:
        return rng.choice(WORDS)
    operator = "+=" if rng.random() < 0.25 else "="
    line = f"{rng.choice(KEYS)} {operator} " + ", ".join(_item(rng) for _ in range(rng.randint(0, 4)))
    if rng.random() < 0.1:
        line += " # " + rng.choice(WORDS)
    if rng.random() < 0.05:
        line += ", \\"
    return line


def _item(rng):
    word = rng.choice(WORDS)
    if rng.random() < 0.3:
        return f'"{word}, {rng.choice(WORDS)}"'
    return word
