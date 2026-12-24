"""Smoke test: crashes when there are no events."""


def solve(data):
    latest = max(event["t"] for event in data["events"])
    answer = []
    for i in range(data["count"]):
        low = data["start"] + i * data["width"]
        totals = {}
        if low > latest:
            answer.append([])
            continue
        for event in data["events"]:
            if low <= event["t"] < low + data["width"]:
                totals[event["key"]] = totals.get(event["key"], 0) + event["value"]
        ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)
        answer.append([list(pair) for pair in ranked[: data["k"]]])
    return answer
