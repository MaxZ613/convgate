"""Wrong: keeps every key whose total ties with the last one inside the cut."""
from collections import Counter


def solve(data):
    answer = []
    for i in range(data["count"]):
        low = data["start"] + i * data["width"]
        totals = Counter()
        for event in data["events"]:
            if low <= event["t"] < low + data["width"]:
                totals[event["key"]] += event["value"]
        ranked = totals.most_common()
        if len(ranked) > data["k"]:
            smallest = ranked[data["k"] - 1][1]
            ranked = [(key, total) for key, total in ranked if total >= smallest]
        answer.append([[key, total] for key, total in ranked])
    return answer
