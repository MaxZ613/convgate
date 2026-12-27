def solve(data):
    events = data.get("events", []) or []
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    # Keep original index for stable ordering of same-time events.
    indexed = list(enumerate(events))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))
    ordered = [e for _, e in indexed]

    # Assign users to events lacking one: next event on same device with a user.
    assigned = [None] * len(ordered)
    # Traverse backwards per device.
    next_user_by_device = {}
    for i in range(len(ordered) - 1, -1, -1):
        e = ordered[i]
        dev = e["device"]
        if e["user"] is not None:
            next_user_by_device[dev] = e["user"]
            assigned[i] = e["user"]
        else:
            assigned[i] = next_user_by_device.get(dev)

    left_out = sum(1 for u in assigned if u is None)

    # Group events by user, preserving time order.
    per_user = {}
    for i, e in enumerate(ordered):
        u = assigned[i]
        if u is None:
            continue
        per_user.setdefault(u, []).append(e)

    sessions = []  # dicts with user, start, end, clicks, source

    for user, evs in per_user.items():
        # Remove repeated clicks.
        kept_clicks_last = None  # (page, time) of last kept click
        filtered = []
        for e in evs:
            if e["type"] == "click":
                if (kept_clicks_last is not None
                        and kept_clicks_last[0] == e["page"]
                        and e["time"] - kept_clicks_last[1] <= repeat):
                    continue
                kept_clicks_last = (e["page"], e["time"])
            filtered.append(e)

        cur = None  # open session state
        for e in filtered:
            t = e["time"]
            if cur is not None:
                ended = False
                if t - cur["last_event"] >= idle:
                    ended = True
                elif t - cur["first_click"] > max_length:
                    ended = True
                elif cur["leave"]:
                    ended = True
                elif e["type"] == "click" and e["source"] is not None \
                        and cur["source"] is not None and e["source"] != cur["source"]:
                    ended = True
                if ended:
                    sessions.append(cur)
                    cur = None
            if cur is None:
                if e["type"] == "click":
                    cur = {
                        "user": user,
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": e["source"],
                        "first_click": t,
                        "last_event": t,
                        "last_click": t,
                        "leave": False,
                    }
                # ping/leave with no open session is ignored
            else:
                cur["last_event"] = t
                if e["type"] == "click":
                    cur["clicks"] += 1
                    cur["last_click"] = t
                    cur["end"] = t
                    if cur["source"] is None and e["source"] is not None:
                        cur["source"] = e["source"]
                elif e["type"] == "leave":
                    cur["leave"] = True
                    cur["end"] = t
                # ping: only keeps alive
        if cur is not None:
            sessions.append(cur)

    # Keep per-user creation order for ties; sessions list is built per user in order.
    out_sessions = []
    for s in sessions:
        out_sessions.append({
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"],
        })

    # Stable sort: by start, then user (code point order). Python str comparison is by code point.
    # Within the same user, original order is preserved by stability since per-user lists are appended in order.
    out_sessions.sort(key=lambda s: (s["start"], s["user"]))

    lengths = [s["end"] - s["start"] for s in out_sessions if s["clicks"] >= 2]
    if lengths:
        total = sum(lengths)
        n = len(lengths)
        average = (2 * total + n) // (2 * n)  # round half up
    else:
        average = None

    return {"sessions": out_sessions, "average": average, "left_out": left_out}
