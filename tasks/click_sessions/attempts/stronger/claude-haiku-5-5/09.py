def solve(data):
    events = data.get("events", []) or []
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    # Index original order for stable sorting by time
    indexed = list(enumerate(events))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))
    ordered = [e for _, e in indexed]

    # Assign users to events lacking a user: next event on same device with user
    assigned = [None] * len(ordered)
    # Process in reverse time order, tracking next user per device
    next_user = {}
    for i in range(len(ordered) - 1, -1, -1):
        e = ordered[i]
        if e["user"] is not None:
            assigned[i] = e["user"]
            next_user[e["device"]] = e["user"]
        else:
            assigned[i] = next_user.get(e["device"])

    left_out = sum(1 for u in assigned if u is None)

    # Group events by user, preserving time order
    by_user = {}
    for i, e in enumerate(ordered):
        u = assigned[i]
        if u is None:
            continue
        by_user.setdefault(u, []).append(e)

    sessions = []
    for user, evs in by_user.items():
        # Repeated click removal
        kept_clicks_last = None  # (page, time) of last kept click
        filtered = []
        for e in evs:
            if e["type"] == "click":
                if kept_clicks_last is not None:
                    p, t = kept_clicks_last
                    if p == e["page"] and e["time"] - t <= repeat:
                        continue
                kept_clicks_last = (e["page"], e["time"])
            filtered.append(e)

        # Session formation
        open_s = None  # dict with start, end, clicks, source, last_time, ended_leave
        user_sessions = []

        def close(s):
            if s is not None:
                user_sessions.append(s)

        for e in filtered:
            t = e["time"]
            typ = e["type"]
            if open_s is not None:
                ended = False
                if t - open_s["last_time"] >= idle:
                    ended = True
                elif t - open_s["first_click"] > max_length:
                    ended = True
                elif open_s["leave"]:
                    ended = True
                elif typ == "click" and e["source"] is not None \
                        and open_s["source"] is not None and e["source"] != open_s["source"]:
                    ended = True
                if ended:
                    close(open_s)
                    open_s = None

            if open_s is None:
                if typ == "click":
                    open_s = {
                        "first_click": t,
                        "last_time": t,
                        "end": t,
                        "clicks": 1,
                        "source": e["source"],
                        "leave": False,
                    }
                    open_s["end"] = t
                    open_s["_end_set"] = True
                continue

            # Event belongs to the open session
            open_s["last_time"] = t
            if typ == "click":
                open_s["clicks"] += 1
                open_s["end"] = t
                if open_s["source"] is None and e["source"] is not None:
                    open_s["source"] = e["source"]
            elif typ == "leave":
                open_s["leave"] = True
                open_s["end"] = t
            # ping: only keeps alive

        close(open_s)

        for s in user_sessions:
            sessions.append({
                "user": user,
                "start": s["first_click"],
                "end": s["end"],
                "clicks": s["clicks"],
                "source": s["source"],
            })

    sessions.sort(key=lambda s: (s["start"], s["user"]))

    lengths = [s["end"] - s["start"] for s in sessions if s["clicks"] >= 2]
    if lengths:
        total = sum(lengths)
        n = len(lengths)
        average = (2 * total + n) // (2 * n)
    else:
        average = None

    return {
        "sessions": sessions,
        "average": average,
        "left_out": left_out,
    }
