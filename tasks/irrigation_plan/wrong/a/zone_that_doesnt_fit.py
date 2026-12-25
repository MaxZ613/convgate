"""Wrong: after the first zone that doesn't fit, no more zones are placed that day."""


def day_states(data):
    states = []
    delay = 0
    for number, rain in enumerate(data["rain"], start=1):
        off = number in data["off_days"]
        if rain >= data["rain_limit"]:
            delay = data["rain_delay"]
            state = "rain"
        elif off:
            state = "off"
        elif delay:
            delay -= 1
            state = "rain"
        else:
            state = "open"
        states.append("off" if off else state)
    return states


def find_start(running, flowing, earliest, length, flow, data):
    """The first minute from which `length` minutes in a row have room for the zone, or None."""
    streak = 0
    for minute in range(earliest, data["close"]):
        if running[minute] < data["max_zones"] and flowing[minute] + flow <= data["max_flow"]:
            streak += 1
            if streak == length:
                return minute + 1 - length
        else:
            streak = 0
    return None


def solve(data):
    zones = data["zones"]
    due = [z["first_due"] for z in zones]
    rain_since = [0] * len(zones)
    report = []

    for day, state in enumerate(day_states(data), start=1):
        rain_since = [r + data["rain"][day - 1] for r in rain_since]
        entry = {"day": day, "status": state, "runs": [], "skipped": [], "put_off": []}
        report.append(entry)
        if state != "open":
            continue

        turns = []
        for i, zone in enumerate(zones):
            if due[i] > day:
                continue
            length = (zone["minutes"] * data["percent"] + 99) // 100
            if not zone["covered"]:
                length -= data["minutes_per_mm"] * rain_since[i]
            if length < data["min_run"]:
                entry["skipped"].append(zone["name"])
                due[i] = day + zone["interval"]
                rain_since[i] = 0
            else:
                turns.append((due[i], -length, i))

        running = [0] * 1440
        flowing = [0] * 1440
        earliest = data["open"]
        turns.sort()
        for turn, (_, negative, i) in enumerate(turns):
            zone, length = zones[i], -negative
            start = find_start(running, flowing, earliest, length, zone["flow"], data)
            if start is None:
                entry["put_off"] = [zones[k]["name"] for _, _, k in turns[turn:]]
                break
            for minute in range(start, start + length):
                running[minute] += 1
                flowing[minute] += zone["flow"]
            entry["runs"].append({"zone": zone["name"], "start": start, "end": start + length})
            earliest = start
            due[i] = day + zone["interval"]
            rain_since[i] = 0
    return report
