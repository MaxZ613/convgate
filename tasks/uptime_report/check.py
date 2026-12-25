"""The reference answer, and the check the graders use. Every input has exactly one answer."""
from datetime import datetime

ORIGIN = datetime(2000, 1, 1)


def _minute(text):
    return int((datetime.strptime(text, "%Y-%m-%d %H:%M") - ORIGIN).total_seconds()) // 60


def _bad_stretches(reports, quorum):
    """[first, after the last] of every stretch, in order, from a sweep over the ends of all reports."""
    changes = {}
    for report in reports:
        changes.setdefault(_minute(report["start"]), []).append((report["probe"], 1))
        changes.setdefault(_minute(report["end"]) + 1, []).append((report["probe"], -1))
    stretches, covering, was_bad = [], {}, False
    for minute in sorted(changes):
        for probe, change in changes[minute]:
            covering[probe] = covering.get(probe, 0) + change
        bad = sum(number > 0 for number in covering.values()) >= quorum
        if bad and not was_bad:
            stretches.append([minute, None])
        elif was_bad and not bad:
            stretches[-1][1] = minute
        was_bad = bad
    return stretches


def _merged(ranges, gap):
    """Ranges with at most `gap` minutes between them made into one."""
    merged = []
    for start, end in sorted(ranges):
        if merged and start - merged[-1][1] <= gap:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def _cut(ranges, first, last):
    return [(max(start, first), min(end, last)) for start, end in ranges if start < last and end > first]


def _excused(windows, first, last, allowance):
    """The excused part of the windows in one month."""
    left, excused = allowance, []
    for start, end in _cut(windows, first, last):
        if left > 0:
            end = min(end, start + left)
            excused.append((start, end))
            left -= end - start
    return excused


def _size(ranges):
    return sum(end - start for start, end in ranges)


def _availability(service, down):
    return (service - down) * 100_000 // service if service else None


def reference(data):
    incidents = _merged(_bad_stretches(data["reports"], data["quorum"]), data["join_gap"])
    incidents = [(start, end) for start, end in incidents if end - start >= data["min_length"]]
    windows = []
    for window in data["maintenance"]:
        start = _minute(window["start"])
        if start - _minute(window["announced"]) >= data["notice"] * 60:
            windows.append((start, _minute(window["end"])))
    windows = _merged(windows, 0)

    rows, service_sum, down_sum = [], 0, 0
    year, month = map(int, data["first_month"].split("-"))
    for _ in range(data["months"]):
        after = (year + month // 12, month % 12 + 1)
        first, last = ((datetime(y, m, 1) - ORIGIN).days * 1440 for y, m in ((year, month), after))
        excused = _excused(windows, first, last, data["allowance"])
        down = _cut(incidents, first, last)
        down_time = _size(down) - sum(_size(_cut(down, start, end)) for start, end in excused)
        service = last - first - _size(excused)
        rows.append({
            "month": f"{year}-{month:02}",
            "incidents": sum(first <= start < last for start, _ in incidents),
            "excused": _size(excused),
            "down": down_time,
            "availability": _availability(service, down_time),
        })
        service_sum, down_sum = service_sum + service, down_sum + down_time
        year, month = after
    return {"months": rows, "overall": _availability(service_sum, down_sum)}


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not dict or output.keys() != expected.keys():
        return "not an object with the keys months and overall"
    rows = output["months"]
    if type(rows) is not list or len(rows) != len(expected["months"]):
        return f"not a list of {len(expected['months'])} months"
    for got, want in zip(rows, expected["months"]):
        if type(got) is not dict or got.keys() != want.keys():
            return f"{want['month']}: not an object with the right keys"
        for key in want:
            if type(got[key]) is not type(want[key]) or got[key] != want[key]:
                return f"{want['month']}: {key} is not {want[key]}"
    if type(output["overall"]) is not type(expected["overall"]) or output["overall"] != expected["overall"]:
        return f"overall is not {expected['overall']}"
    return None
