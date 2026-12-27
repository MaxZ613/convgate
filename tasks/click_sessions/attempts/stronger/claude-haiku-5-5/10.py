def solve(data):
    events = data.get("events", []) or []
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    # Index events with original position for stable ordering by time.
    indexed = list(enumerate(events))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))
    ordered = [e for _, e in indexed]

    # Assign users to events lacking one: next event on same device with a user.
    assigned = [None] * len(ordered)
    # Process in reverse order to find next user per device.
    next_user_by_device = {}
    for i in range(len(ordered) - 1, -1, -1):
        e = ordered[i]
        if e["user"] is not None:
            assigned[i] = e["user"]
            next_user_by_device[e["device"]] = e["user"]
        else:
            assigned[i] = next_user_by_device.get(e["device"])

    left_out = sum(1 for u in assigned if u is None)

    # Group events by user, preserving time order.
    per_user = {}
    for i, e in enumerate(ordered):
        u = assigned[i]
        if u is None:
            continue
        per_user.setdefault(u, []).append(e)

    sessions = []  # dicts with user, start, end, clicks, source, and seq for ordering
    seq = 0

    for user, evs in per_user.items():
        # Remove repeated clicks.
        kept_clicks_info = []  # list of (time, page) kept, for repeat checks
        last_kept = None  # (time, page) of last kept click
        filtered = []
        for e in evs:
            if e["type"] == "click":
                if last_kept is not None and last_kept[1] == e["page"] \
                        and e["time"] - last_kept[0] <= repeat:
                    # removed click
                    continue
                last_kept = (e["time"], e["page"])
                filtered.append(e)
            else:
                filtered.append(e)

        # Form sessions.
        open_s = None  # dict with fields
        for e in filtered:
            t = e["time"]
            if open_s is not None:
                ended = False
                if t - open_s["last_event"] >= idle:
                    ended = True
                elif t - open_s["first_click"] > max_length:
                    ended = True
                elif open_s["left"]:
                    ended = True
                elif e["type"] == "click" and e["source"] is not None \
                        and open_s["source"] is not None and e["source"] != open_s["source"]:
                    ended = True
                if ended:
                    sessions.append((open_s, seq))
                    seq += 1
                    open_s = None

            if open_s is None:
                if e["type"] == "click":
                    open_s = {
                        "user": user,
                        "first_click": t,
                        "last_event": t,
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": e["source"],
                        "left": False,
                    }
                # ping/leave with no open session: ignored
                continue

            # Event belongs to open session.
            open_s["last_event"] = t
            if e["type"] == "click":
                open_s["clicks"] += 1
                open_s["end"] = t
                if open_s["source"] is None and e["source"] is not None:
                    open_s["source"] = e["source"]
            elif e["type"] == "leave":
                open_s["left"] = True
                open_s["end"] = t
            # ping: only keeps alive

        if open_s is not None:
            sessions.append((open_s, seq))
            seq += 1

    # Build output.
    sessions.sort(key=lambda p: (p[0]["start"], p[0]["user"], p[1]))
    out_sessions = []
    lengths = []
    for s, _ in sessions:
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
