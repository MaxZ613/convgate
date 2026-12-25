"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

No running state: a session is the longest run of events that satisfies the rules, found by testing every prefix, and
what is left after it is handled the same way.
"""
import json
from fractions import Fraction
from math import floor


def _owner(events, place):
    event = events[place]
    later = [(other["time"], n, other["user"]) for n, other in enumerate(events)
             if other["device"] == event["device"] and other["user"] is not None
             and (other["time"], n) >= (event["time"], place)]
    return min(later)[2] if later else None


def _drop_repeats(clicks, repeat):
    """Places of the clicks to drop: from each kept click on, the ones directly after it that repeat it."""
    dropped = set()
    while clicks:
        (_, first), *clicks = clicks
        while clicks and clicks[0][1]["page"] == first["page"] and clicks[0][1]["time"] <= first["time"] + repeat:
            dropped.add(clicks.pop(0)[0])
    return dropped


def _is_session(run, idle, max_length):
    times = [event["time"] for event in run]
    return (
        run[0]["type"] == "click"
        and all(b - a < idle for a, b in zip(times, times[1:]))
        and times[-1] - times[0] <= max_length
        and "leave" not in [event["type"] for event in run[:-1]]
        and len({event["source"] for event in run} - {None}) <= 1
    )


def _split(events, idle, max_length):
    while events:
        if events[0]["type"] != "click":
            events = events[1:]
            continue
        size = 1
        while size < len(events) and _is_session(events[: size + 1], idle, max_length):
            size += 1
        yield events[:size]
        events = events[size:]


def _row(user, run):
    clicks = [event for event in run if event["type"] == "click"]
    closing = run[-1] if run[-1]["type"] == "leave" else clicks[-1]
    return {
        "user": user,
        "start": run[0]["time"],
        "end": closing["time"],
        "clicks": len(clicks),
        "source": next((event["source"] for event in clicks if event["source"] is not None), None),
    }


def reference(data):
    events = data["events"]
    owners = [_owner(events, place) for place in range(len(events))]
    rows = []
    for user in set(owners) - {None}:
        own = sorted((n for n in range(len(events)) if owners[n] == user), key=lambda n: (events[n]["time"], n))
        dropped = _drop_repeats([(n, events[n]) for n in own if events[n]["type"] == "click"], data["repeat"])
        runs = _split([events[n] for n in own if n not in dropped], data["idle"], data["max_length"])
        rows += [(row["start"], user, number, row) for number, row in enumerate(_row(user, run) for run in runs)]
    rows = [row for *_, row in sorted(rows, key=lambda entry: entry[:3])]
    lengths = [row["end"] - row["start"] for row in rows if row["clicks"] > 1]
    average = floor(Fraction(sum(lengths), len(lengths)) + Fraction(1, 2)) if lengths else None
    return {"sessions": rows, "average": average, "left_out": owners.count(None)}


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"
