"""Wrong: it picks the top `k` keys over all events and shows only those in each window."""
from collections import Counter


def solve(data):
    overall = Counter()
    for event in data["events"]:
        overall[event["key"]] += event["value"]
    top = {key for key, _ in overall.most_common(data["k"])}

    answer = []
    for i in range(data["count"]):
        low = data["start"] + i * data["width"]
        totals = Counter()
        for event in data["events"]:
            if event["key"] in top and low <= event["t"] < low + data["width"]:
                totals[event["key"]] += event["value"]
        answer.append([[key, total] for key, total in totals.most_common()])
    return answer
