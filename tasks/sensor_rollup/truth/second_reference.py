"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Nothing is carried from one interval to the next: every field is looked up from its definition.
"""
import json


def _beats(readings, a, b):
    """Is reading number `a` used rather than number `b`, which has the same time?"""
    first, other = readings[a]["received"], readings[b]["received"]
    return first > other or (first == other and a < b)


def _remaining(readings):
    """(time, value) of the readings that are left after resends and suspect ones are gone."""
    for a, reading in enumerate(readings):
        rivals = [b for b, other in enumerate(readings) if b != a and other["time"] == reading["time"]]
        if all(_beats(readings, a, b) for b in rivals) and not reading["suspect"]:
            yield reading["time"], reading["value"]


def _lowest_reaching(values, share, whole):
    """The lowest value v for which at least share/whole of the values are v or lower."""
    return min(v for v in values if whole * sum(other <= v for other in values) >= share * len(values))


def reference(data):
    left = list(_remaining(data["readings"]))
    ends = [data["start"] + n * data["width"] for n in range(1, data["count"] + 1)]
    inside = [[value for time, value in left if end - data["width"] < time <= end] for end in ends]
    medians = [_lowest_reaching(values, 1, 2) if values else None for values in inside]

    def value(i):
        source = max((j for j in range(i + 1) if inside[j]), default=None)
        return None if source is None or i - source > data["max_fill"] else medians[source]

    shown = [value(i) for i in range(data["count"])]

    def alarm(i):
        """The latest value that says on or off decides; values between the limits say nothing."""
        decisive = [v for v in shown[: i + 1] if v is not None and (v >= data["alarm_on"] or v < data["alarm_off"])]
        return bool(decisive) and decisive[-1] >= data["alarm_on"]

    measured = [median for median in medians if median is not None]
    return {
        "intervals": [
            {"label": end, "readings": len(inside[i]), "value": shown[i], "alarm": alarm(i)}
            for i, end in enumerate(ends)
        ],
        "summary": _lowest_reaching(measured, data["percentile"], 100) if measured else None,
    }


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"
