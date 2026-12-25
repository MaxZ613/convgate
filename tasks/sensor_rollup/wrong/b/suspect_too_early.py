"""Wrong: removes suspect readings first, so an older reading can take the place of one."""
from itertools import groupby


def solve(data):
    usable = [reading for reading in data["readings"] if not reading["suspect"]]
    order = sorted(enumerate(usable), key=lambda pair: (pair[1]["time"], -pair[1]["received"], pair[0]))
    best = [next(group)[1] for _, group in groupby(order, key=lambda pair: pair[1]["time"])]
    queue = [(reading["time"], reading["value"]) for reading in best]

    at = 0
    while at < len(queue) and queue[at][0] <= data["start"]:
        at += 1

    rows = []
    own = []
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
            own.append(shown)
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

    own.sort()
    summary = own[-(-data["percentile"] * len(own) // 100) - 1] if own else None
    return {"intervals": rows, "summary": summary}
