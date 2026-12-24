"""Compute each event's window by floor division, then take the k largest with a heap."""
import heapq
from collections import defaultdict


def solve(data):
    windows = defaultdict(lambda: defaultdict(int))
    for event in data["events"]:
        windows[(event["t"] - data["start"]) // data["width"]][event["key"]] += event["value"]
    return [
        [[key, total] for total, key in heapq.nlargest(data["k"], ((t, k) for k, t in windows[i].items()))]
        if i in windows else []
        for i in range(data["count"])
    ]
