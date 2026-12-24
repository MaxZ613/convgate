"""The reference answer, and the check the graders use. Every input has exactly one answer."""


def reference(data):
    chosen = {}
    for reading in data["readings"]:
        rival = chosen.get(reading["time"])
        if rival is None or reading["received"] > rival["received"]:
            chosen[reading["time"]] = reading
    used = [reading for reading in chosen.values() if not reading["suspect"]]

    values = [[] for _ in range(data["count"])]
    for reading in used:
        place = (reading["time"] - data["start"] - 1) // data["width"]
        if 0 <= place < data["count"]:
            values[place].append(reading["value"])

    intervals, measured = [], []
    value, filled, alarm = None, 0, False
    for i, inside in enumerate(values):
        if inside:
            value, filled = sorted(inside)[(len(inside) - 1) // 2], 0
            measured.append(value)
        else:
            filled += 1
            if filled > data["max_fill"]:
                value = None
        if value is not None:
            alarm = value >= data["alarm_off"] if alarm else value >= data["alarm_on"]
        label = data["start"] + (i + 1) * data["width"]
        intervals.append({"label": label, "readings": len(inside), "value": value, "alarm": alarm})

    position = (data["percentile"] * len(measured) + 99) // 100
    summary = sorted(measured)[position - 1] if measured else None
    return {"intervals": intervals, "summary": summary}


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not dict or output.keys() != expected.keys():
        return "not an object with the keys intervals and summary"
    rows = output["intervals"]
    if type(rows) is not list or len(rows) != len(expected["intervals"]):
        return f"not a list of {len(expected['intervals'])} intervals"
    for i, (got, want) in enumerate(zip(rows, expected["intervals"])):
        if type(got) is not dict or got.keys() != want.keys():
            return f"interval {i}: not an object with the right keys"
        for key in want:
            if type(got[key]) is not type(want[key]) or got[key] != want[key]:
                return f"interval {i}: {key} is not {want[key]}"
    if type(output["summary"]) is not type(expected["summary"]) or output["summary"] != expected["summary"]:
        return f"summary is not {expected['summary']}"
    return None
