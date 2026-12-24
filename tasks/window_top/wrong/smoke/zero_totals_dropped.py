"""Smoke test: a key whose total is 0 is dropped."""


def solve(data):
    answer = []
    for i in range(data["count"]):
        low = data["start"] + i * data["width"]
        totals = {}
        for event in data["events"]:
            if low <= event["t"] < low + data["width"]:
                totals[event["key"]] = totals.get(event["key"], 0) + event["value"]
        ranked = sorted(((k, t) for k, t in totals.items() if t), key=lambda item: item[1], reverse=True)
        answer.append([list(pair) for pair in ranked[: data["k"]]])
    return answer
