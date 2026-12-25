"""Wrong: a zone that isn't watered on the day it is due waits for its next turn, `interval` days later."""
import heapq


class Zone:
    def __init__(self, settings, place):
        self.name, self.flow, self.place = settings["name"], settings["flow"], place
        self.full, self.interval = settings["minutes"], settings["interval"]
        self.covered = settings["covered"]
        self.due = settings["first_due"]
        self.rain = 0  # millimetres since the last watering

    def run_time(self, data):
        minutes = -(-self.full * data["percent"] // 100)
        return minutes if self.covered else minutes - self.rain * data["minutes_per_mm"]

    def water(self, day):
        self.due, self.rain = day + self.interval, 0


def place(queue, data):
    """Splits (length, zone) pairs into runs (zone, start, end) and zones that don't fit."""
    runs, late = [], []
    clock, free_zones, free_flow = data["open"], data["max_zones"], data["max_flow"]
    ends = []  # (end, flow) of zones that run
    for length, zone in queue:
        start, zones_left, flow_left, passed = clock, free_zones, free_flow, []
        while zones_left < 1 or flow_left < zone.flow:
            end = heapq.heappop(ends)
            passed.append(end)
            start, zones_left, flow_left = max(start, end[0]), zones_left + 1, flow_left + end[1]
        if start + length > data["close"]:
            late.append(zone)
            for end in passed:  # as if it had never been tried
                heapq.heappush(ends, end)
            continue
        clock, free_zones, free_flow = start, zones_left - 1, flow_left - zone.flow
        heapq.heappush(ends, (start + length, zone.flow))
        while ends and ends[0][0] <= clock:
            free_zones, free_flow = free_zones + 1, free_flow + heapq.heappop(ends)[1]
        runs.append((zone, start, start + length))
    return runs, late


def solve(data):
    zones = [Zone(settings, number) for number, settings in enumerate(data["zones"])]
    off_days = set(data["off_days"])
    delay = 0  # how many more days that aren't off days the rain stop lasts
    plan = []
    for day, rain in enumerate(data["rain"], 1):
        for zone in zones:
            zone.rain += rain
            if zone.due < day:
                zone.due += zone.interval
        entry = {"day": day, "status": "open", "runs": [], "skipped": [], "put_off": []}
        plan.append(entry)
        wet = rain >= data["rain_limit"]
        if wet:
            delay = data["rain_delay"]
        if day in off_days:
            entry["status"] = "off"
            continue
        if wet or delay:
            entry["status"] = "rain"
            delay -= not wet
            continue

        queue = []
        for zone in zones:
            if zone.due == day:
                length = zone.run_time(data)
                if length < data["min_run"]:
                    entry["skipped"].append(zone.name)
                    zone.water(day)
                else:
                    queue.append((length, zone))
        queue.sort(key=lambda pair: (pair[1].due, -pair[0], pair[1].place))
        runs, late = place(queue, data)
        for zone, start, end in runs:
            entry["runs"].append({"zone": zone.name, "start": start, "end": end})
            zone.water(day)
        entry["put_off"] = [zone.name for zone in late]
    return plan
