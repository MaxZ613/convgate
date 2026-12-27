def solve(data):
    events = data.get("events", []) or []
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    # Index events with original order for stable sorting by time
    indexed = list(enumerate(events))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))
    ordered = [e for _, e in indexed]

    # Assign users to events: an event without user takes the user of the next
    # event on the same device that has one.
    assigned_user = [None] * len(ordered)
    next_user_by_device = {}
    for i in range(len(ordered) - 1, -1, -1):
        e = ordered[i]
        if e["user"] is not None:
            next_user_by_device[e["device"]] = e["user"]
            assigned_user[i] = e["user"]
        else:
            assigned_user[i] = next_user_by_device.get(e["device"])

    left_out = sum(1 for u in assigned_user if u is None)

    # Group events per user, preserving time order
    per_user = {}
    for i, e in enumerate(ordered):
        u = assigned_user[i]
        if u is None:
            continue
        per_user.setdefault(u, []).append(e)

    sessions = []  # dicts with user, start, end, clicks, source, order_key

    for user, evs in per_user.items():
        # Remove repeated clicks
        kept = []
        last_kept_click = None  # (page, time)
        for e in evs:
            if e["type"] == "click":
                if last_kept_click is not None:
                    lpage, ltime = last_kept_click
                    if lpage == e["page"] and e["time"] - ltime <= repeat:
                        continue
                last_kept_click = (e["page"], e["time"])
            kept.append(e)

        # Form sessions
        cur = None  # open session state
        user_sessions = []
        for e in kept:
            t = e["time"]
            if cur is not None:
                ended = False
                if t - cur["last_time"] >= idle:
                    ended = True
                elif t - cur["start"] > max_length:
                    ended = True
                elif cur["leave"]:
                    ended = True
                elif e["type"] == "click" and e["source"] is not None \
                        and cur["source"] is not None and e["source"] != cur["source"]:
                    ended = True
                if ended:
                    user_sessions.append(cur)
                    cur = None

            if cur is None:
                if e["type"] == "click":
                    cur = {
                        "user": user,
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": e["source"],
                        "last_time": t,
                        "leave": False,
                        "first_click_time": t,
                    }
                    if e["source"] is not None:
                        cur["source"] = e["source"]
                # ping or leave with no open session: ignored
                continue

            # Event belongs to the open session
            cur["last_time"] = t
            if e["type"] == "click":
                cur["clicks"] += 1
                cur["end"] = t
                if cur["source"] is None and e["source"] is not None:
                    cur["source"] = e["source"]
            elif e["type"] == "leave":
                cur["leave"] = True
                cur["end"] = t
            # ping: only keeps session alive

        if cur is not None:
            user_sessions.append(cur)

        sessions.extend(user_sessions)

    # Sort: by start, then user; same user keeps began-order (stable sort on list order)
    sessions.sort(key=lambda s: (s["start"], s["user"]))

    out_sessions = []
    total = 0
    count = 0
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
            count += 1

    if count == 0:
        average = None
    else:
        # round half up
        average = (2 * total + count) // (2 * count)

    return {
        "sessions": out_sessions,
        "average": average,
        "left_out": left_out,
    }
