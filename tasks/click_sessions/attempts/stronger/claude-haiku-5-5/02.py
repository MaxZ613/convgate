def solve(data):
    events = data.get("events", []) or []
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    # indexed order by time (stable: keeps listing order for equal times)
    indexed = list(enumerate(events))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))
    ordered = [e for _, e in indexed]

    # Assign users to event-less-user events: next event on same device with a user.
    assigned = [None] * len(ordered)
    # Process in reverse time order, tracking the next user per device.
    next_user_by_device = {}
    for i in range(len(ordered) - 1, -1, -1):
        e = ordered[i]
        dev = e["device"]
        if e["user"] is not None:
            assigned[i] = e["user"]
            next_user_by_device[dev] = e["user"]
        else:
            assigned[i] = next_user_by_device.get(dev)

    left_out = sum(1 for u in assigned if u is None)

    # Group events per user, preserving order.
    per_user = {}
    for i, e in enumerate(ordered):
        u = assigned[i]
        if u is None:
            continue
        per_user.setdefault(u, []).append(e)

    sessions = []  # dicts with user, start, end, clicks, source

    for user, evs in per_user.items():
        # Remove repeated clicks.
        kept = []  # list of events kept (clicks and others)
        last_kept_click = None  # (page, time) of last kept click
        for e in evs:
            if e["type"] == "click":
                if last_kept_click is not None:
                    lp, lt = last_kept_click
                    if lp == e["page"] and e["time"] - lt <= repeat:
                        continue
                last_kept_click = (e["page"], e["time"])
            kept.append(e)

        # Form sessions.
        cur = None  # dict with start, last_event_time, first_click_time, end, clicks, source, closed
        user_sessions = []

        def close(s):
            if s is not None:
                user_sessions.append(s)

        for e in kept:
            t = e["time"]
            typ = e["type"]
            if cur is not None:
                ended = False
                if t - cur["last"] >= idle:
                    ended = True
                elif t - cur["first_click"] > max_length:
                    ended = True
                elif cur["left"]:
                    ended = True
                elif typ == "click" and e["source"] is not None and cur["source"] is not None \
                        and e["source"] != cur["source"]:
                    ended = True
                if ended:
                    close(cur)
                    cur = None

            if cur is None:
                if typ == "click":
                    cur = {
                        "user": user,
                        "start": t,
                        "first_click": t,
                        "last": t,
                        "end": t,
                        "clicks": 1,
                        "source": e["source"],
                        "left": False,
                    }
                # ping/leave without open session: ignored
                continue

            # session is open and continues with this event
            cur["last"] = t
            if typ == "click":
                cur["clicks"] += 1
                cur["end"] = t
                if cur["source"] is None and e["source"] is not None:
                    cur["source"] = e["source"]
            elif typ == "leave":
                cur["left"] = True
                cur["end"] = t
            # ping: only keeps alive

        close(cur)
        sessions.extend(user_sessions)

    # Filter to sessions with clicks >= 1 (all sessions begin with click).
    # Sort by start, then user; stable keeps per-user order.
    sessions.sort(key=lambda s: (s["start"], s["user"]))

    out_sessions = []
    total = 0
    cnt = 0
    for s in sessions:
        out_sessions.append({
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"],
        })
        if s["clicks"] >= 2:
            total += s["end"] - s["start"]
            cnt += 1

    if cnt == 0:
        average = None
    else:
        # round half up for nonnegative values
        average = (2 * total + cnt) // (2 * cnt)

    return {"sessions": out_sessions, "average": average, "left_out": left_out}
