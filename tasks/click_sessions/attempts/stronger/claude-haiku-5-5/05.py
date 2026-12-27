def solve(data):
    events = data.get("events", []) or []
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    indexed = list(enumerate(events))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))
    ordered = [e for _, e in indexed]

    # Assign users to events without a user: the next event on the same device with a user.
    assigned = [None] * len(ordered)
    # Process from the end, tracking the next known user per device.
    next_user = {}
    for i in range(len(ordered) - 1, -1, -1):
        e = ordered[i]
        dev = e["device"]
        if e["user"] is not None:
            assigned[i] = e["user"]
            next_user[dev] = e["user"]
        else:
            assigned[i] = next_user.get(dev)

    left_out = sum(1 for u in assigned if u is None)

    # Group events by user, preserving sorted order.
    by_user = {}
    for i, e in enumerate(ordered):
        u = assigned[i]
        if u is None:
            continue
        by_user.setdefault(u, []).append(e)

    sessions = []

    for user, evs in by_user.items():
        # Remove repeated clicks.
        kept = []
        last_kept_click = None  # (page, time)
        for e in evs:
            if e["type"] == "click":
                if last_kept_click is not None:
                    lp, lt = last_kept_click
                    if lp == e["page"] and e["time"] - lt <= repeat:
                        continue
                last_kept_click = (e["page"], e["time"])
                kept.append(e)
            else:
                kept.append(e)

        # Form sessions.
        cur = None  # dict with start, end, clicks, source, first_click, last_event_time, ended
        user_sessions = []

        def close(s):
            user_sessions.append(s)

        for e in kept:
            t = e["time"]
            typ = e["type"]
            if cur is not None:
                ended = False
                if t - cur["last_event"] >= idle:
                    ended = True
                elif t - cur["first_click"] > max_length:
                    ended = True
                elif cur["leave"]:
                    ended = True
                elif typ == "click" and e.get("source") is not None \
                        and cur["source"] is not None and e["source"] != cur["source"]:
                    ended = True
                if ended:
                    close(cur)
                    cur = None

            if cur is None:
                if typ == "click":
                    cur = {
                        "user": user,
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": e.get("source"),
                        "first_click": t,
                        "last_event": t,
                        "last_click": t,
                        "leave": False,
                    }
                # ping/leave without open session is ignored
                continue

            # Add event to open session.
            cur["last_event"] = t
            if typ == "click":
                cur["clicks"] += 1
                cur["end"] = t
                cur["last_click"] = t
                if cur["source"] is None and e.get("source") is not None:
                    cur["source"] = e["source"]
            elif typ == "leave":
                cur["leave"] = True
                cur["end"] = t

        if cur is not None:
            close(cur)

        for s in user_sessions:
            sessions.append({
                "user": s["user"],
                "start": s["start"],
                "end": s["end"],
                "clicks": s["clicks"],
                "source": s["source"],
            })

    sessions.sort(key=lambda s: (s["start"], s["user"]))

    # Stable sort already keeps per-user begin order for equal start/user.
    lengths = [s["end"] - s["start"] for s in sessions if s["clicks"] >= 2]
    if lengths:
        total = sum(lengths)
        n = len(lengths)
        average = (2 * total + n) // (2 * n)
    else:
        average = None

    return {"sessions": sessions, "average": average, "left_out": left_out}
