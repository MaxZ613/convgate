def solve(data):
    events = data.get("events", []) or []
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    indexed = list(enumerate(events))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))
    ordered = [e for _, e in indexed]

    # Assign users to events without a user: next event on same device with a user.
    n = len(ordered)
    assigned = [None] * n
    # Process backwards per device: track next known user on each device.
    next_user_by_device = {}
    for i in range(n - 1, -1, -1):
        e = ordered[i]
        dev = e["device"]
        if e["user"] is not None:
            assigned[i] = e["user"]
            next_user_by_device[dev] = e["user"]
        else:
            assigned[i] = next_user_by_device.get(dev)

    left_out = sum(1 for u in assigned if u is None)

    # Group events by user, preserving global order.
    per_user = {}
    for i in range(n):
        u = assigned[i]
        if u is None:
            continue
        per_user.setdefault(u, []).append(ordered[i])

    sessions = []
    for user, evs in per_user.items():
        # Remove repeated clicks.
        kept = []  # list of events (clicks kept, pings, leaves all kept for session logic)
        last_kept_click = None  # (page, time) of last kept click
        filtered = []
        for e in evs:
            if e["type"] == "click":
                if (last_kept_click is not None
                        and last_kept_click[0] == e["page"]
                        and e["time"] - last_kept_click[1] <= repeat):
                    continue
                last_kept_click = (e["page"], e["time"])
            filtered.append(e)

        # Form sessions.
        cur = None  # dict with start, last_time, first_click_time, end, clicks, source, ended
        user_sessions = []

        def close(s):
            if s is not None:
                user_sessions.append(s)

        for e in filtered:
            t = e["time"]
            if cur is not None:
                ended = False
                if t - cur["last_time"] >= idle:
                    ended = True
                elif t - cur["first_click"] > max_length:
                    ended = True
                elif cur["left"]:
                    ended = True
                elif e["type"] == "click" and e["source"] is not None \
                        and cur["source"] is not None and e["source"] != cur["source"]:
                    ended = True
                if ended:
                    close(cur)
                    cur = None

            if cur is None:
                if e["type"] == "click":
                    cur = {
                        "start": t,
                        "first_click": t,
                        "last_time": t,
                        "end": t,
                        "clicks": 1,
                        "source": e["source"],
                        "left": False,
                    }
                # ping/leave with no open session: ignored
                continue

            # Event belongs to open session.
            cur["last_time"] = t
            if e["type"] == "click":
                cur["clicks"] += 1
                cur["end"] = t
                if cur["source"] is None and e["source"] is not None:
                    cur["source"] = e["source"]
            elif e["type"] == "leave":
                cur["end"] = t
                cur["left"] = True
            # ping: only keeps alive

        close(cur)

        for s in user_sessions:
            sessions.append({
                "user": user,
                "start": s["start"],
                "end": s["end"],
                "clicks": s["clicks"],
                "source": s["source"],
            })

    # Sort by start, then user (code point order), stable for same user.
    sessions.sort(key=lambda s: (s["start"], s["user"]))

    lengths = [s["end"] - s["start"] for s in sessions if s["clicks"] >= 2]
    if lengths:
        total = sum(lengths)
        cnt = len(lengths)
        average = (2 * total + cnt) // (2 * cnt)
    else:
        average = None

    return {"sessions": sessions, "average": average, "left_out": left_out}
