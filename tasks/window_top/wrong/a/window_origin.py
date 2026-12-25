"""Wrong: it lines the windows up with multiples of `width` instead of with `start`."""
import heapq
from collections import defaultdict


def solve(data):
    width = data["width"]
    first = data["start"] // width
    windows = defaultdict(lambda: defaultdict(int))
    for event in data["events"]:
        windows[event["t"] // width - first][event["key"]] += event["value"]
    return [
        [[key, total] for total, key in heapq.nlargest(data["k"], ((t, k) for k, t in windows[i].items()))]
        if i in windows else []
        for i in range(data["count"])
    ]
