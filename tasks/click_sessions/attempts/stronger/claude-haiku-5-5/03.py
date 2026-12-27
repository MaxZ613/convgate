def solve(data):
    events = data.get("events", []) or []
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    indexed = list(enumerate(events))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))
    ordered = [e for _, e in indexed]

    # Assign users to events without a user: next event on same device with a user.
    assigned = [None] * len(ordered)
    # Process from the end, tracking the next known user per device.
    next_user_by_device = {}
    for i in range(len(ordered) - 1, -1, -1):
        e = ordered[i]
        if e.get("user") is not None:
            assigned[i] = e["user"]
            next_user_by_device[e["device"]] = e["user"]
        else:
            assigned[i] = next_user_by_device.get(e["device"])

    left_out = sum(1 for u in assigned if u is None)

    # Group events by user, preserving time order.
    by_user = {}
    for i, e in enumerate(ordered):
        u = assigned[i]
        if u is None:
            continue
        by_user.setdefault(u, []).append(e)

    all_sessions = []  # (start, user, order_index, dict)
    order_counter = 0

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

        # Form sessions.
        sessions = []
        cur = None  # dict with keys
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
                    sessions.append(cur)
                    cur = None
            if cur is None:
                if typ == "click":
                    cur = {
                        "user": user,
                        "first_click": t,
                        "last_event": t,
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": e.get("source"),
                        "leave": False,
                        "order": order_counter,
                    }
                    order_counter += 1
                # ping/leave with no open session is ignored
                continue
            # Append event to open session.
            cur["last_event"] = t
            if typ == "click":
                cur["clicks"] += 1
                cur["end"] = t
                if cur["source"] is None and e.get("source") is not None:
                    cur["source"] = e["source"]
            elif typ == "leave":
                cur["leave"] = True
                cur["end"] = t
        if cur is not None:
            sessions.append(cur)

        for s in sessions:
            all_sessions.append(s)

    all_sessions.sort(key=lambda s: (s["start"], s["user"], s["order"]))

    out_sessions = []
    lengths = []
    for s in all_sessions:
        out_sessions.append({
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"],
        })
        if s["clicks"] >= 2:
            lengths.append(s["end"] - s["start"])

    if lengths:
        total = sum(lengths)
        n = len(lengths)
        average = (2 * total + n) // (2 * n)
    else:
        average = None

    return {"sessions": out_sessions, "average": average, "left_out": left_out}
