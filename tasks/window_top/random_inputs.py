"""The graders' random inputs: plain ranges, written from spec.md alone before any wrong solution existed.

Nothing here aims at window boundaries or ties, on purpose. Don't tune it to catch more.
"""


def generate(rng):
    """One input. `rng` is a random.Random."""
    return {
        "events": [
            {"t": rng.randint(-100, 100), "key": rng.choice("abcdef"), "value": rng.randint(-100, 100)}
            for _ in range(rng.randint(0, 20))
        ],
        "start": rng.randint(-100, 100),
        "width": rng.randint(1, 50),
        "count": rng.randint(1, 6),
        "k": rng.randint(1, 5),
    }
