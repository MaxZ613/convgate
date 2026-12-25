"""Which inputs spec.md allows."""
BIG = 2**53


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    """Each check may rely on the ones before it, as only the first problem is asked for."""
    if not _has_keys(data, "events", "start", "width", "count", "k"):
        yield "the input needs exactly the keys events, start, width, count and k"
    if not _is_int(data["start"], 1 - BIG, BIG - 1):
        yield "start is not an integer below 2^53 in size"
    for name, high in ("width", 3600), ("count", 50), ("k", BIG - 1):
        if not _is_int(data[name], 1, high):
            yield f"{name} is not an integer from 1 to {high}"
    if data["start"] + data["count"] * data["width"] >= BIG:
        yield "the last window ends at 2^53 or later"
    events = data["events"]
    if type(events) is not list or len(events) > 100:
        yield "events is not a list of at most 100"
    for n, event in enumerate(events):
        if not _has_keys(event, "t", "key", "value"):
            yield f"event {n} needs exactly the keys t, key and value"
        if type(event["key"]) is not str:
            yield f"the key of event {n} is not text"
        for name in "t", "value":
            if not _is_int(event[name], 1 - BIG, BIG - 1):
                yield f"{name} of event {n} is not an integer below 2^53 in size"
    values = [event["value"] for event in events]
    if max(sum(v for v in values if v > 0), -sum(v for v in values if v < 0)) >= BIG:
        yield "values can add up to 2^53 or more in size"


def _has_keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _is_int(value, low, high):
    return type(value) is int and low <= value <= high
