"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Days are settled from their definition, not with a counter, and each day is a table of minutes that zones are written into.
"""
import json


def _status(data, day):
    if day in data["off_days"]:
        return "off"
    if data["rain"][day - 1] >= data["rain_limit"]:
        return "rain"
    for wet in range(1, day):
        if data["rain"][wet - 1] >= data["rain_limit"]:
            passed = [d for d in range(wet + 1, day + 1) if d not in data["off_days"]]
            if len(passed) <= data["rain_delay"]:
                return "rain"
    return "open"


def _run_time(data, zone, last, day):
    whole, rest = divmod(zone["minutes"] * data["percent"], 100)
    minutes = whole + (rest > 0)
    if zone["covered"]:
        return minutes
    return minutes - sum(rain * data["minutes_per_mm"] for d, rain in enumerate(data["rain"], 1) if last < d <= day)


def reference(data):
    history = {zone["name"]: [] for zone in data["zones"]}  # the days on which each zone was watered

    def due_since(zone):
        days = history[zone["name"]]
        return days[-1] + zone["interval"] if days else zone["first_due"]

    plan = []
    for day in range(1, len(data["rain"]) + 1):
        entry = {"day": day, "status": _status(data, day), "runs": [], "skipped": [], "put_off": []}
        plan.append(entry)
        if entry["status"] != "open":
            continue
        due = [zone for zone in data["zones"] if due_since(zone) <= day]
        times = {zone["name"]: _run_time(data, zone, max(history[zone["name"]], default=0), day) for zone in due}
        entry["skipped"] = [zone["name"] for zone in due if times[zone["name"]] < data["min_run"]]

        queue = [zone for zone in due if zone["name"] not in entry["skipped"]]
        queue.sort(key=lambda zone: times[zone["name"]], reverse=True)  # both sorts keep equal ones in order
        queue.sort(key=due_since)
        zones_on, flow_on = [0] * data["close"], [0] * data["close"]
        earliest = data["open"]
        for zone in queue:
            length = times[zone["name"]]
            for start in range(earliest, data["close"] - length + 1):
                run = range(start, start + length)
                if all(zones_on[m] < data["max_zones"] and flow_on[m] + zone["flow"] <= data["max_flow"] for m in run):
                    break
            else:
                entry["put_off"].append(zone["name"])
                continue
            for minute in range(start, start + length):
                zones_on[minute] += 1
                flow_on[minute] += zone["flow"]
            earliest = start
            entry["runs"].append({"zone": zone["name"], "start": start, "end": start + length})
        for name in entry["skipped"] + [run["zone"] for run in entry["runs"]]:
            history[name].append(day)
    return plan


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"
