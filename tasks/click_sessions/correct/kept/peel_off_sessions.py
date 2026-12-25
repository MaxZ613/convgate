"""Peel one session after another off the front of each user's event list."""

from fractions import Fraction
from math import floor


def session_size(events, idle, max_length):
    """How many of the events, the first of which is a click, belong to the session it begins."""
    source = events[0]["source"]
    for i in range(1, len(events)):
        previous, event = events[i - 1], events[i]
        if previous["type"] == "leave":
            return i
        if event["time"] >= previous["time"] + idle:
            return i
        if event["time"] > events[0]["time"] + max_length:
            return i
        if event["source"] is not None:
            if source is None:
                source = event["source"]
            elif source != event["source"]:
                return i
    return len(events)


def summary(user, events):
    clicks = [e for e in events if e["type"] == "click"]
    last = events[-1] if events[-1]["type"] == "leave" else clicks[-1]
    return {
        "user": user,
        "start": clicks[0]["time"],
        "end": last["time"],
        "clicks": len(clicks),
        "source": next((c["source"] for c in clicks if c["source"] is not None), None),
    }


def sessions_of(user, events, data):
    found = []
    while events:
        if events[0]["type"] != "click":
            events = events[1:]
            continue
        size = session_size(events, data["idle"], data["max_length"])
        found.append(summary(user, events[:size]))
        events = events[size:]
    return found


def without_repeats(events, repeat):
    page, time = None, None
    for event in events:
        if event["type"] != "click":
            yield event
        elif event["page"] != page or event["time"] > time + repeat:
            page, time = event["page"], event["time"]
            yield event


def solve(data):
    ordered = sorted(data["events"], key=lambda e: e["time"])
    waiting = {}  # device -> positions of events still without a user
    user_at = {}
    for position, event in enumerate(ordered):
        queue = waiting.setdefault(event["device"], [])
        queue.append(position)
        if event["user"] is not None:
            user_at.update(dict.fromkeys(queue, event["user"]))
            queue.clear()

    sessions = []
    for user in set(user_at.values()):
        own = [ordered[p] for p in sorted(user_at) if user_at[p] == user]
        sessions.extend(sessions_of(user, list(without_repeats(own, data["repeat"])), data))
    sessions.sort(key=lambda s: (s["start"], s["user"]))

    lengths = [s["end"] - s["start"] for s in sessions if s["clicks"] > 1]
    return {
        "sessions": sessions,
        "average": floor(Fraction(sum(lengths), len(lengths)) + Fraction(1, 2)) if lengths else None,
        "left_out": len(ordered) - len(user_at),
    }
