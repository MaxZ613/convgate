"""Scans the readings again for every interval and finds median and percentile by counting."""


def lowest_covering(values, percent):
    """The lowest value that at least this percentage of the values don't exceed."""
    for candidate in sorted(set(values)):
        if 100 * sum(value <= candidate for value in values) >= percent * len(values):
            return candidate
    return None


def solve(data):
    readings = data["readings"]

    def replaced(index):
        mine = readings[index]
        for other_index, other in enumerate(readings):
            if other["time"] == mine["time"]:
                if other["received"] > mine["received"]:
                    return True
                if other["received"] == mine["received"] and other_index < index:
                    return True
        return False

    kept = [(r["time"], r["value"]) for i, r in enumerate(readings) if not r["suspect"] and not replaced(i)]
    rows = []
    measured = []
    for label in range(data["start"] + data["width"], data["start"] + data["width"] * data["count"] + 1, data["width"]):
        inside = [value for time, value in kept if label - data["width"] < time <= label]
        value = lowest_covering(inside, 50)
        if inside:
            measured.append(value)
        else:
            # Look back at the intervals before this one for a measured value close enough to fill from.
            for row in rows[::-1][:data["max_fill"]]:
                if row["readings"]:
                    value = row["value"]
                    break
        was_on = bool(rows) and rows[-1]["alarm"]
        if value is None:
            alarm = was_on
        else:
            alarm = value >= data["alarm_on"] or (was_on and not value < data["alarm_off"])
        rows.append({"label": label, "readings": len(inside), "value": value, "alarm": alarm})
    return {"intervals": rows, "summary": lowest_covering(measured, data["percentile"])}
