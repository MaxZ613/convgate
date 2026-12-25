"""Wrong: it lists keys with no event in the window with total 0."""
from collections import Counter


def solve(data):
    keys = {event["key"] for event in data["events"]}
    answer = []
    for i in range(data["count"]):
        low = data["start"] + i * data["width"]
        totals = Counter(dict.fromkeys(keys, 0))
        for event in data["events"]:
            if low <= event["t"] < low + data["width"]:
                totals[event["key"]] += event["value"]
        answer.append([[key, total] for key, total in totals.most_common(data["k"])])
    return answer
