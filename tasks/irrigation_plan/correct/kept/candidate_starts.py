"""Try the opening time and the ends of earlier runs as start times, with running totals for the rain."""

from itertools import accumulate


def status_of(day, data):
    if day in data["off_days"]:
        return "off"
    wet = [d for d in range(1, day + 1) if data["rain"][d - 1] >= data["rain_limit"]]
    if wet:
        since = sum(d not in data["off_days"] for d in range(wet[-1] + 1, day + 1))
        if since <= data["rain_delay"]:
            return "rain"
    return "open"


def start_time(placed, flow, data):
    earliest = max((start for _, start, _, _ in placed), default=data["open"])
    ends = {end for _, _, end, _ in placed if end > earliest}
    for start in sorted({earliest} | ends):
        # Nothing placed starts later than this, so the load can only fall during the run.
        flows = [f for _, _, end, f in placed if end > start]
        if len(flows) + 1 <= data["max_zones"] and sum(flows) + flow <= data["max_flow"]:
            return start


def solve(data):
    rain_until = [0, *accumulate(data["rain"])]
    full = {z["name"]: -(-z["minutes"] * data["percent"] // 100) for z in data["zones"]}
    due = {z["name"]: z["first_due"] for z in data["zones"]}
    last = dict.fromkeys(due, 0)
    position = {name: i for i, name in enumerate(due)}

    days = []
    for day in range(1, len(data["rain"]) + 1):
        status = status_of(day, data)
        placed, skipped, put_off = [], [], []
        if status == "open":
            length = {}
            for zone in data["zones"]:
                name = zone["name"]
                if due[name] <= day:
                    rain = 0 if zone["covered"] else rain_until[day] - rain_until[last[name]]
                    length[name] = full[name] - rain * data["minutes_per_mm"]
            skipped = [name for name in length if length[name] < data["min_run"]]
            to_run = [zone for zone in data["zones"] if zone["name"] in length and zone["name"] not in skipped]
            to_run.sort(key=lambda z: (due[z["name"]], -length[z["name"]], position[z["name"]]))
            for zone in to_run:
                name = zone["name"]
                start = start_time(placed, zone["flow"], data)
                end = start + length[name]
                if end <= data["close"]:
                    placed.append((name, start, end, zone["flow"]))
                else:
                    put_off.append(name)
            for zone in data["zones"]:
                if zone["name"] in length and zone["name"] not in put_off:
                    last[zone["name"]] = day
                    due[zone["name"]] = day + zone["interval"]
        days.append(
            {
                "day": day,
                "status": status,
                "runs": [{"zone": name, "start": start, "end": end} for name, start, end, _ in placed],
                "skipped": skipped,
                "put_off": put_off,
            }
        )
    return days
