"""Wrong: takes the values of filled intervals into the percentile."""
from itertools import groupby


def solve(data):
    order = sorted(enumerate(data["readings"]), key=lambda pair: (pair[1]["time"], -pair[1]["received"], pair[0]))
    best = [next(group)[1] for _, group in groupby(order, key=lambda pair: pair[1]["time"])]
    queue = [(reading["time"], reading["value"]) for reading in best if not reading["suspect"]]

    at = 0
    while at < len(queue) and queue[at][0] <= data["start"]:
        at += 1

    rows = []
    last_value, fills_left, alarm = None, 0, False
    for end in range(data["start"] + data["width"], data["start"] + data["width"] * data["count"] + 1, data["width"]):
        values = []
        while at < len(queue) and queue[at][0] <= end:
            values.append(queue[at][1])
            at += 1
        if values:
            values.sort()
            middle = len(values) // 2
            shown = last_value = values[middle] if len(values) % 2 else values[middle - 1]
            fills_left = data["max_fill"]
        elif fills_left:
            shown = last_value
            fills_left -= 1
        else:
            shown = None
        if shown is not None:
            if shown >= data["alarm_on"]:
                alarm = True
            elif shown < data["alarm_off"]:
                alarm = False
        rows.append({"label": end, "readings": len(values), "value": shown, "alarm": alarm})

    ranked = sorted(row["value"] for row in rows if row["value"] is not None)
    summary = ranked[-(-data["percentile"] * len(ranked) // 100) - 1] if ranked else None
    return {"intervals": rows, "summary": summary}
