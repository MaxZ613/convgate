"""Wrong: it counts events before the first window or after the last one in the nearest window."""
import heapq
from collections import defaultdict


def solve(data):
    windows = defaultdict(lambda: defaultdict(int))
    for event in data["events"]:
        i = (event["t"] - data["start"]) // data["width"]
        i = min(max(i, 0), data["count"] - 1)
        windows[i][event["key"]] += event["value"]
    return [
        [[key, total] for total, key in heapq.nlargest(data["k"], ((t, k) for k, t in windows[i].items()))]
        if i in windows else []
        for i in range(data["count"])
    ]
