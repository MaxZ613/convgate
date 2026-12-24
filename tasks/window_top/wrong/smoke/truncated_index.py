"""Smoke test: int() rounds towards 0, so events just before the start land in the first window."""


def solve(data):
    windows = [{} for _ in range(data["count"])]
    for event in data["events"]:
        i = int((event["t"] - data["start"]) / data["width"])
        if 0 <= i < data["count"]:
            windows[i][event["key"]] = windows[i].get(event["key"], 0) + event["value"]
    return [
        [list(pair) for pair in sorted(totals.items(), key=lambda item: item[1], reverse=True)[: data["k"]]]
        for totals in windows
    ]
