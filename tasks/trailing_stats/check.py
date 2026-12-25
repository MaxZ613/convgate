"""The reference answer, and the check the graders use. Every input has exactly one answer."""


def reference(data):
    samples = data["samples"]
    order = sorted(range(len(samples)), key=lambda i: samples[i]["time"])
    values = [sample["value"] for sample in samples]  # what later windows see: None once a sample is flagged
    rows = {}
    for i in order:
        time, own = samples[i]["time"], samples[i]["value"]
        begin = time - data["span"]
        for restart in data["restarts"]:
            if restart < time:
                begin = max(begin, restart)
        window = [values[j] for j in order if begin <= samples[j]["time"] < time]
        present = sorted(value for value in window if value is not None)
        missing = len(window) - len(present)

        mean, rank, flagged = None, None, False
        if len(window) >= data["min_samples"] and missing <= data["max_missing"] and present:
            kept = present[1:-1] if len(present) > data["trim_over"] else present
            mean = _nearest(sum(kept), len(kept))
            if own is not None:
                rank = 1 + sum(value >= own for value in present)
                flagged = abs(own - mean) >= data["limit"]
        if flagged:
            values[i] = None
        rows[i] = {"time": time, "samples": len(window), "missing": missing, "mean": mean, "rank": rank, "flagged": flagged}
    return [rows[i] for i in sorted(rows, key=lambda i: (-samples[i]["time"], i))]


def _nearest(total, count):
    """total / count to the nearest whole number, halves towards zero."""
    size = (2 * abs(total) + count - 1) // (2 * count)
    return size if total >= 0 else -size


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not list or len(output) != len(expected):
        return f"not a list of {len(expected)} entries"
    for i, (got, want) in enumerate(zip(output, expected)):
        if type(got) is not dict or got.keys() != want.keys():
            return f"entry {i}: not an object with the right keys"
        for key in want:
            if type(got[key]) is not type(want[key]) or got[key] != want[key]:
                return f"entry {i}: {key} is not {want[key]}"
    return None
