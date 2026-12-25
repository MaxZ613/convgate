"""Wrong: counts an event exactly at the end of a window in that window too."""
from collections import Counter


def solve(data):
    answer = []
    for i in range(data["count"]):
        begin = data["start"] + i * data["width"]
        end = begin + data["width"]
        totals = Counter()
        for event in data["events"]:
            if begin <= event["t"] <= end:
                totals[event["key"]] += event["value"]
        answer.append([[key, total] for key, total in totals.most_common(data["k"])])
    return answer
