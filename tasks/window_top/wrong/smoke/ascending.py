"""Smoke test: the right keys, smallest total first."""


def solve(data):
    answer = []
    for i in range(data["count"]):
        low = data["start"] + i * data["width"]
        totals = {}
        for event in data["events"]:
            if low <= event["t"] < low + data["width"]:
                totals[event["key"]] = totals.get(event["key"], 0) + event["value"]
        ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)
        answer.append([list(pair) for pair in reversed(ranked[: data["k"]])])
    return answer
