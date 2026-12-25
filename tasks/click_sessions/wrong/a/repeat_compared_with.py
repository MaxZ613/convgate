"""Wrong: a click is compared with the click before it, even if that one was removed."""

from collections import defaultdict


def solve(data):
    events = sorted(data["events"], key=lambda e: e["time"])

    next_user = {}
    owners = [None] * len(events)
    for i in range(len(events) - 1, -1, -1):
        device = events[i]["device"]
        if events[i]["user"] is not None:
            next_user[device] = events[i]["user"]
        owners[i] = next_user.get(device)

    by_user = defaultdict(list)
    for owner, event in zip(owners, events):
        if owner is not None:
            by_user[owner].append(event)

    sessions = []
    for user in sorted(by_user):
        kept = drop_repeats(by_user[user], data["repeat"])
        sessions += fold(user, kept, data["idle"], data["max_length"])
    sessions.sort(key=lambda s: s["start"])

    lengths = [s["end"] - s["start"] for s in sessions if s["clicks"] >= 2]
    average = None
    if lengths:
        whole, rest = divmod(sum(lengths), len(lengths))
        average = whole + (2 * rest >= len(lengths))
    return {"sessions": sessions, "average": average, "left_out": owners.count(None)}


def drop_repeats(events, repeat):
    result = []
    last = None
    for event in events:
        if event["type"] == "click":
            before, last = last, event
            if before and before["page"] == event["page"] and event["time"] - before["time"] <= repeat:
                continue
        result.append(event)
    return result


def fold(user, events, idle, max_length):
    done = []
    current = None
    latest = 0
    for event in events:
        now, kind = event["time"], event["type"]
        if current and (now - latest >= idle or now - current["start"] > max_length):
            current = None
        if kind == "click":
            source = event["source"]
            if current and source and current["source"] and source != current["source"]:
                current = None
            if current is None:
                current = {"user": user, "start": now, "end": now, "clicks": 0, "source": None}
                done.append(current)
            current["clicks"] += 1
            current["end"] = now
            current["source"] = current["source"] or source
            latest = now
        elif current:
            latest = now
            if kind == "leave":
                current["end"] = now
                current = None
    return done
