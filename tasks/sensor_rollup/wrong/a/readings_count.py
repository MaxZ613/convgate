"""Wrong: it counts suspect readings in `readings`."""


def solve(data):
    best = {}
    for reading in data["readings"]:
        held = best.get(reading["time"])
        if held is None or reading["received"] > held["received"]:
            best[reading["time"]] = reading

    buckets = [[] for _ in range(data["count"])]
    counts = [0] * data["count"]
    for reading in best.values():
        number = (reading["time"] - data["start"] - 1) // data["width"]
        if 0 <= number < data["count"]:
            counts[number] += 1
            if not reading["suspect"]:
                buckets[number].append(reading["value"])

    intervals = []
    measured = []
    value, filled, alarm = None, 0, False
    for number, bucket in enumerate(buckets):
        if bucket:
            bucket.sort()
            value = bucket[(len(bucket) - 1) // 2]
            measured.append(value)
            filled = 0
        else:
            filled += 1
            if filled > data["max_fill"]:
                value = None
        if value is not None:
            alarm = value >= data["alarm_off"] if alarm else value >= data["alarm_on"]
        intervals.append({"label": data["start"] + (number + 1) * data["width"], "readings": counts[number],
                          "value": value, "alarm": alarm})

    summary = None
    if measured:
        measured.sort()
        summary = measured[(data["percentile"] * len(measured) + 99) // 100 - 1]
    return {"intervals": intervals, "summary": summary}
