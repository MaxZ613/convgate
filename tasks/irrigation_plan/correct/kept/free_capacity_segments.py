"""Keep the opening hours as segments of free capacity and cut each run out of them."""

from fractions import Fraction
from math import ceil


def stopped_by_rain(data):
    """Mark the days that each rain day blocks by walking forward from it."""
    total = len(data["rain"])
    off = set(data["off_days"])
    blocked = set()
    for day, rain in enumerate(data["rain"], 1):
        if rain < data["rain_limit"]:
            continue
        blocked.add(day)
        left = data["rain_delay"]
        following = day + 1
        while left and following <= total:
            if following not in off:
                blocked.add(following)
                left -= 1
            following += 1
    return blocked


def find_room(segments, clock, minutes, flow):
    """The earliest start from `clock` on with room for the zone in every segment it runs through, or None."""
    start = None
    for low, high, places, litres in segments:
        if high <= clock:
            continue
        if places < 1 or litres < flow:
            start = None
            continue
        if start is None:
            start = max(low, clock)
        if high - start >= minutes:
            return start
    return None


def cut_out(segments, start, end, flow):
    result = []
    for low, high, places, litres in segments:
        a, b = max(low, start), min(high, end)
        if a >= b:
            result.append((low, high, places, litres))
            continue
        if low < a:
            result.append((low, a, places, litres))
        result.append((a, b, places - 1, litres - flow))
        if b < high:
            result.append((b, high, places, litres))
    return result


def water(turns, data):
    runs, put_off = [], []
    clock = data["open"]
    segments = [(data["open"], data["close"], data["max_zones"], data["max_flow"])]
    for zone, minutes in turns:
        start = find_room(segments, clock, minutes, zone["flow"])
        if start is None:
            put_off.append(zone["name"])
            continue
        clock = start
        segments = cut_out(segments, start, start + minutes, zone["flow"])
        runs.append({"zone": zone["name"], "start": start, "end": start + minutes})
    return runs, put_off


def solve(data):
    blocked = stopped_by_rain(data)
    watered = {}  # name -> day of the last watering
    result = []
    for day in range(1, len(data["rain"]) + 1):
        status = "off" if day in data["off_days"] else "rain" if day in blocked else "open"
        runs, skipped, put_off = [], [], []
        if status == "open":
            waiting = []
            for zone in data["zones"]:
                last = watered.get(zone["name"])
                due = zone["first_due"] if last is None else last + zone["interval"]
                if due > day:
                    continue
                minutes = ceil(Fraction(zone["minutes"] * data["percent"], 100))
                if not zone["covered"]:
                    minutes -= data["minutes_per_mm"] * sum(data["rain"][last or 0 : day])
                if minutes < data["min_run"]:
                    skipped.append(zone["name"])
                else:
                    waiting.append((due, minutes, zone))
            waiting.sort(key=lambda w: w[1], reverse=True)
            waiting.sort(key=lambda w: w[0])
            runs, put_off = water([(zone, minutes) for _, minutes, zone in waiting], data)
            watered.update(dict.fromkeys(skipped + [r["zone"] for r in runs], day))
        result.append({"day": day, "status": status, "runs": runs, "skipped": skipped, "put_off": put_off})
    return result
