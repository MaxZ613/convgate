"""For each window, scan all events."""
from collections import Counter


def solve(data):
    answer = []
    for i in range(data["count"]):
        low = data["start"] + i * data["width"]
        totals = Counter()
        for event in data["events"]:
            if low <= event["t"] < low + data["width"]:
                totals[event["key"]] += event["value"]
        answer.append([[key, total] for key, total in totals.most_common(data["k"])])
    return answer
