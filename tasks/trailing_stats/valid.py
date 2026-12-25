"""Why spec.md does not allow an input, written from the spec alone."""

LIMITS = {
    "span": (1, 1_000_000), "min_samples": (1, 200), "max_missing": (0, 200), "trim_over": (2, 200),
    "limit": (1, 1_000_000),
}
LAST = 2_000_000_000


def problem(data):
    """The first broken promise as text, or None if the input is allowed."""
    if not isinstance(data, dict) or set(data) != {"samples", "restarts", *LIMITS}:
        return "the input needs exactly the keys samples, restarts, " + ", ".join(LIMITS)
    for key, (low, high) in LIMITS.items():
        if not _whole(data[key], low, high):
            return f"{key} must be a whole number from {low} to {high}"
    if not isinstance(data["samples"], list) or len(data["samples"]) > 200:
        return "samples must be a list of at most 200"
    for index, sample in enumerate(data["samples"]):
        if not isinstance(sample, dict) or set(sample) != {"time", "value"}:
            return f"sample {index} needs exactly the keys time and value"
        if not _whole(sample["time"], 0, LAST):
            return f"sample {index}: time must be a whole number from 0 to {LAST}"
        if sample["value"] is not None and not _whole(sample["value"], -1_000_000, 1_000_000):
            return f"sample {index}: value must be null or a whole number from -1,000,000 to 1,000,000"
    restarts = data["restarts"]
    if not isinstance(restarts, list) or len(restarts) > 20:
        return "restarts must be a list of at most 20"
    if not all(_whole(time, 0, LAST) for time in restarts):
        return f"a restart must be a whole number from 0 to {LAST}"
    if len(set(restarts)) != len(restarts):
        return "two restarts have the same time"
    return None


def _whole(value, low, high):
    return type(value) is int and low <= value <= high
