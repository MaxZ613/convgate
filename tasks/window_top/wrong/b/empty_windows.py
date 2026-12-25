"""Wrong: leaves out the windows that have no events."""
import heapq
from collections import defaultdict


def solve(data):
    windows = defaultdict(lambda: defaultdict(int))
    for event in data["events"]:
        windows[(event["t"] - data["start"]) // data["width"]][event["key"]] += event["value"]
    return [
        [[key, total] for total, key in heapq.nlargest(data["k"], ((t, k) for k, t in windows[i].items()))]
        for i in sorted(windows) if 0 <= i < data["count"]
    ]
