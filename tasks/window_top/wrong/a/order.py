"""Wrong: it lists the largest totals of a window smallest first."""
from collections import Counter
from operator import itemgetter


def solve(data):
    answer = []
    for i in range(data["count"]):
        low = data["start"] + i * data["width"]
        totals = Counter()
        for event in data["events"]:
            if low <= event["t"] < low + data["width"]:
                totals[event["key"]] += event["value"]
        ranked = sorted(totals.items(), key=itemgetter(1))
        answer.append([[key, total] for key, total in ranked[-data["k"]:]])
    return answer
