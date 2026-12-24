"""How often each generator hits the cases that matter. Run it: python tasks/window_top/truth/boundaries.py"""
import random
import sys
from collections import Counter
from pathlib import Path


def cases(data):
    """The names of the boundary cases this input holds."""
    start, width, count = data["start"], data["width"], data["count"]
    end = start + count * width
    found = set()
    if not data["events"]:
        found.add("no events")
    windows = [Counter() for _ in range(count)]
    for event in data["events"]:
        t = event["t"]
        if start <= t < end:
            windows[(t - start) // width][event["key"]] += event["value"]
            if (t - start) % width == 0:
                found.add("event on a window's start")
                if t > start:
                    found.add("event on an inner window's end")
            if (t - start) % width == width - 1:
                found.add("event one before a window's end")
            if t < 0:
                found.add("event inside at a negative time")
        elif t == end:
            found.add("event on the last window's end")
        elif start - width < t < start:
            found.add("event less than one width before the start")
    for totals in windows:
        ranked = sorted(totals.values(), reverse=True)
        k = data["k"]
        if len(ranked) > k and ranked[k - 1] == ranked[k]:
            found.add("tie across the cut")
        if 0 in ranked[:k]:
            found.add("zero total in the top k")
        if not ranked:
            found.add("empty window")
    return found


def rates(generate, seed, n):
    """{case: number of inputs, out of n, that hold it}."""
    rng = random.Random(seed)
    return Counter(case for _ in range(n) for case in cases(generate(rng)))


if __name__ == "__main__":
    here = Path(__file__).resolve()
    sys.path.insert(0, str(here.parents[3]))
    from convgate import graders, truth
    from convgate.task import load_module

    ours = rates(load_module(here.parents[1] / "random_inputs.py").generate, graders.SEED, graders.N)
    theirs = rates(load_module(here.parent / "inputs.py").generate, truth.SEED, truth.N)
    print(f"{'case':<45}{f'random (of {graders.N})':>18}{f'truth (of {truth.N})':>18}")
    for case in sorted(ours | theirs):
        print(f"{case:<45}{ours[case]:>18}{theirs[case]:>18}")
