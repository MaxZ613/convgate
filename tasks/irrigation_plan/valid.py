"""Why spec.md does not allow an input, written from the spec alone."""
import re

LIMITS = {
    "rain_limit": (1, 100), "rain_delay": (0, 10), "open": (0, 1439), "close": (1, 1440), "max_zones": (1, 20),
    "max_flow": (1, 1000), "percent": (1, 200), "minutes_per_mm": (0, 20), "min_run": (1, 60),
}
ZONE = {"name", "first_due", "interval", "minutes", "flow", "covered"}


def problem(data):
    """The first broken promise as text, or None if the input is allowed."""
    if not isinstance(data, dict) or set(data) != {"rain", "off_days", "zones", *LIMITS}:
        return "the input needs exactly the keys rain, off_days, zones, " + ", ".join(LIMITS)
    for key, (low, high) in LIMITS.items():
        if not _whole(data[key], low, high):
            return f"{key} must be a whole number from {low} to {high}"
    if data["close"] <= data["open"]:
        return "close must be later than open"
    rain, off_days, zones = data["rain"], data["off_days"], data["zones"]
    if not isinstance(rain, list) or not 1 <= len(rain) <= 60:
        return "rain must have 1 to 60 days"
    if not all(_whole(amount, 0, 100) for amount in rain):
        return "rain must be whole numbers from 0 to 100"
    if not isinstance(off_days, list) or not all(_whole(day, 1, len(rain)) for day in off_days):
        return "off_days must be a list of days of the period"
    if len(set(off_days)) != len(off_days):
        return "off_days has a repeat"
    if not isinstance(zones, list) or not 1 <= len(zones) <= 20:
        return "there must be 1 to 20 zones"
    for index, zone in enumerate(zones):
        reason = _zone_problem(zone, data["max_flow"])
        if reason:
            return f"zone {index}: {reason}"
    if len({zone["name"] for zone in zones}) != len(zones):
        return "two zones have the same name"
    return None


def _zone_problem(zone, max_flow):
    if not isinstance(zone, dict) or set(zone) != ZONE:
        return "a zone needs exactly the keys " + ", ".join(sorted(ZONE))
    if not isinstance(zone["name"], str) or not re.fullmatch(r"[a-z]{1,12}", zone["name"]):
        return "name must be 1 to 12 letters a to z"
    for key, high in (("first_due", 60), ("interval", 60), ("minutes", 600), ("flow", max_flow)):
        if not _whole(zone[key], 1, high):
            return f"{key} must be a whole number from 1 to {high}"
    if not isinstance(zone["covered"], bool):
        return "covered must be true or false"
    return None


def _whole(value, low, high):
    return type(value) is int and low <= value <= high
