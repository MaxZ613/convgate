"""The reference answer, and the check the graders use. Every input has exactly one answer."""


def _statuses(data):
    """What each day is: "open", "off" or "rain"."""
    delay, statuses = 0, []
    for day, rain in enumerate(data["rain"], start=1):
        off = day in data["off_days"]
        if rain >= data["rain_limit"]:
            delay = data["rain_delay"]
            status = "off" if off else "rain"
        elif off:
            status = "off"
        elif delay > 0:
            delay -= 1
            status = "rain"
        else:
            status = "open"
        statuses.append(status)
    return statuses


def _earliest(data, runs, flow):
    """The earliest minute at which one more zone can start; `runs` are (start, end, flow)."""
    start = max([data["open"], *(run[0] for run in runs)])
    while True:
        running = [run for run in runs if run[1] > start]  # none starts later, so this only gets smaller
        if len(running) < data["max_zones"] and sum(run[2] for run in running) + flow <= data["max_flow"]:
            return start
        start = min(run[1] for run in running)


def reference(data):
    zones = data["zones"]
    due = [zone["first_due"] for zone in zones]
    watered = [0] * len(zones)
    plan = []
    for day, status in enumerate(_statuses(data), start=1):
        skipped, queue = [], []
        for i, zone in enumerate(zones):
            if status != "open" or due[i] > day:
                continue
            minutes = (zone["minutes"] * data["percent"] + 99) // 100
            if not zone["covered"]:
                minutes -= data["minutes_per_mm"] * sum(data["rain"][watered[i]:day])
            if minutes < data["min_run"]:
                skipped.append(i)
            else:
                queue.append((due[i], -minutes, i))

        placed, runs, put_off = [], [], []
        for _, negative, i in sorted(queue):
            start = _earliest(data, runs, zones[i]["flow"])
            end = start - negative
            if end > data["close"]:
                put_off.append(i)
            else:
                runs.append((start, end, zones[i]["flow"]))
                placed.append(i)
        for i in skipped + placed:
            watered[i], due[i] = day, day + zones[i]["interval"]
        plan.append({
            "day": day,
            "status": status,
            "runs": [{"zone": zones[i]["name"], "start": run[0], "end": run[1]} for i, run in zip(placed, runs)],
            "skipped": [zones[i]["name"] for i in skipped],
            "put_off": [zones[i]["name"] for i in put_off],
        })
    return plan


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not list or len(output) != len(expected):
        return f"not a list of {len(expected)} days"
    for got, want in zip(output, expected):
        where = f"day {want['day']}"
        if type(got) is not dict or got.keys() != want.keys():
            return f"{where}: not an object with the right keys"
        if type(got["day"]) is not int or got["day"] != want["day"]:
            return f"{where}: wrong day number"
        for key in ("status", "skipped", "put_off"):
            if type(got[key]) is not type(want[key]) or got[key] != want[key]:
                return f"{where}: {key} is not {want[key]}"
        if type(got["runs"]) is not list or len(got["runs"]) != len(want["runs"]):
            return f"{where}: not {len(want['runs'])} runs"
        for run, right in zip(got["runs"], want["runs"]):
            if type(run) is not dict or run != right or any(type(run[key]) is not type(right[key]) for key in right):
                return f"{where}: a run is not {right}"
    return None
