"""Wrong: samples with the same time that are listed earlier are part of a sample's window."""
from collections import deque


def solve(data):
    ordered = sorted(data["samples"], key=lambda sample: sample["time"])
    restarts = deque(sorted(data["restarts"]))
    queue = deque()  # (time, value), with None for missing and flagged samples
    rows = []
    for sample in ordered:
        time, value = sample["time"], sample["value"]
        while restarts and restarts[0] < time:
            restart = restarts.popleft()
            while queue and queue[0][0] < restart:
                queue.popleft()
        while queue and queue[0][0] < time - data["span"]:
            queue.popleft()

        known = [value for _, value in queue if value is not None]
        missing = len(queue) - len(known)
        usable = bool(known) and len(queue) >= data["min_samples"] and missing <= data["max_missing"]
        mean = rounded_mean(known, data["trim_over"]) if usable else None

        ranked = usable and value is not None
        flagged = ranked and abs(value - mean) >= data["limit"]
        rows.append({
            "time": time, "samples": len(queue), "missing": missing, "mean": mean,
            "rank": len(known) + 1 - sum(other < value for other in known) if ranked else None,
            "flagged": flagged,
        })
        queue.append((time, None if flagged else value))
    return sorted(rows, key=lambda row: -row["time"])


def rounded_mean(values, trim_over):
    total, count = sum(values), len(values)
    if count > trim_over:
        total -= max(values) + min(values)
        count -= 2
    whole, rest = divmod(abs(total), count)
    if 2 * rest > count:
        whole += 1
    return whole if total > 0 else -whole
