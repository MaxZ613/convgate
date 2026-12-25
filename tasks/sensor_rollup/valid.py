"""Which inputs spec.md allows."""
LATEST, LARGEST = 2 * 10**9, 10**6
LIMITS = {
    "start": (0, LATEST),
    "width": (1, 86400),
    "count": (1, 100),
    "max_fill": (0, 100),
    "percentile": (1, 100),
    "alarm_on": (-LARGEST, LARGEST),
    "alarm_off": (-LARGEST, LARGEST),
}


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    """Each check may rely on the ones before it, as only the first problem is asked for."""
    if not _has_keys(data, "readings", *LIMITS):
        yield f"the input needs exactly the keys readings, {', '.join(LIMITS)}"
    for name, (low, high) in LIMITS.items():
        if not _is_int(data[name], low, high):
            yield f"{name} is not an integer from {low} to {high}"
    if data["alarm_off"] > data["alarm_on"]:
        yield "alarm_off is above alarm_on"
    readings = data["readings"]
    if type(readings) is not list or len(readings) > 200:
        yield "readings is not a list of at most 200"
    for n, reading in enumerate(readings):
        if not _has_keys(reading, "time", "received", "value", "suspect"):
            yield f"reading {n} needs exactly the keys time, received, value and suspect"
        for name in "time", "received":
            if not _is_int(reading[name], 0, LATEST):
                yield f"{name} of reading {n} is not an integer from 0 to {LATEST}"
        if reading["received"] < reading["time"]:
            yield f"reading {n} was received before it was taken"
        if not _is_int(reading["value"], -LARGEST, LARGEST):
            yield f"value of reading {n} is not an integer from {-LARGEST} to {LARGEST}"
        if type(reading["suspect"]) is not bool:
            yield f"suspect of reading {n} is not true or false"


def _has_keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _is_int(value, low, high):
    return type(value) is int and low <= value <= high
