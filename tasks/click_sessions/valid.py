"""Why spec.md does not allow an input, written from the spec alone."""
import re

EVENT = {"time", "device", "user", "type", "page", "source"}


def problem(data):
    """The first broken promise as text, or None if the input is allowed."""
    if not isinstance(data, dict) or set(data) != {"events", "idle", "max_length", "repeat"}:
        return "the input needs exactly the keys events, idle, max_length and repeat"
    for key, low in (("idle", 1), ("max_length", 1), ("repeat", 0)):
        if not _whole(data[key], low, 1_000_000):
            return f"{key} must be a whole number from {low} to 1,000,000"
    if not isinstance(data["events"], list) or len(data["events"]) > 300:
        return "events must be a list of at most 300"
    for index, event in enumerate(data["events"]):
        reason = _event_problem(event)
        if reason:
            return f"event {index}: {reason}"
    return None


def _event_problem(event):
    if not isinstance(event, dict) or set(event) != EVENT:
        return "an event needs exactly the keys " + ", ".join(sorted(EVENT))
    if not _whole(event["time"], 0, 2_000_000_000):
        return "time must be a whole number from 0 to 2,000,000,000"
    if not _text(event["device"]):
        return "device must be 1 to 20 characters from a-z, 0-9, - and /"
    if event["type"] not in ("click", "ping", "leave"):
        return "type must be click, ping or leave"
    for key in ("user", "page", "source"):
        if event[key] is not None and not _text(event[key]):
            return f"{key} must be null or 1 to 20 characters from a-z, 0-9, - and /"
    if event["type"] == "click":
        return "a click needs a page" if event["page"] is None else None
    if event["page"] is not None or event["source"] is not None:
        return "a ping or leave has no page and no source"
    return None


def _text(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9/-]{1,20}", value) is not None


def _whole(value, low, high):
    return type(value) is int and low <= value <= high
