"""Wrong: the mean is already trimmed when the window has exactly `trim_over` values."""
from collections import deque
from itertools import groupby


def solve(data):
    ordered = sorted(data["samples"], key=lambda sample: sample["time"])
    restarts = deque(sorted(data["restarts"]))
    queue = deque()  # (time, value), with None for missing and flagged samples
    blocks = []
    for time, group in groupby(ordered, key=lambda sample: sample["time"]):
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

        block, fresh = [], []
        for sample in group:
            value = sample["value"]
            ranked = usable and value is not None
            flagged = ranked and abs(value - mean) >= data["limit"]
            block.append({
                "time": time, "samples": len(queue), "missing": missing, "mean": mean,
                "rank": len(known) + 1 - sum(other < value for other in known) if ranked else None,
                "flagged": flagged,
            })
            fresh.append((time, None if flagged else value))
        queue.extend(fresh)
        blocks.append(block)
    return [row for block in reversed(blocks) for row in block]


def rounded_mean(values, trim_over):
    total, count = sum(values), len(values)
    if count >= trim_over and count > 2:
        total -= max(values) + min(values)
        count -= 2
    whole, rest = divmod(abs(total), count)
    if 2 * rest > count:
        whole += 1
    return whole if total > 0 else -whole
