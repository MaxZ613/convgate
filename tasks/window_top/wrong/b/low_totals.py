"""Wrong: leaves out keys whose total is 0 or negative."""
import heapq
from collections import defaultdict


def solve(data):
    windows = defaultdict(lambda: defaultdict(int))
    for event in data["events"]:
        windows[(event["t"] - data["start"]) // data["width"]][event["key"]] += event["value"]
    return [
        [[key, total] for total, key in heapq.nlargest(data["k"], ((t, k) for k, t in windows[i].items() if t > 0))]
        if i in windows else []
        for i in range(data["count"])
    ]
