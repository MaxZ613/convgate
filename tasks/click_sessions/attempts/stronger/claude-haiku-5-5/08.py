def solve(data):
    events = data.get("events", [])
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    # Index events in original order for stable tie-breaking on equal times.
    indexed = list(enumerate(events))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))

    # Assign users: events without user take the next user-bearing event on same device.
    # Process in reverse time order per device.
    assigned = {}  # original index -> user or None
    device_next_user = {}  # device -> user of next user-bearing event (scanning backwards)
    for idx, ev in reversed(indexed):
        dev = ev["device"]
        if ev["user"] is not None:
            device_next_user[dev] = ev["user"]
            assigned[idx] = ev["user"]
        else:
            assigned[idx] = device_next_user.get(dev)

    left_out = sum(1 for idx, _ in indexed if assigned[idx] is None)

    # Group events per user in time order.
    per_user = {}
    for idx, ev in indexed:
        u = assigned[idx]
        if u is None:
            continue
        per_user.setdefault(u, []).append(ev)

    sessions = []
    for user, evs in per_user.items():
        # Remove repeated clicks.
        kept = []  # list of events (click events kept, and pings/leaves)
        last_kept_click = None
        filtered = []
        for ev in evs:
            if ev["type"] == "click":
                if (last_kept_click is not None
                        and last_kept_click["page"] == ev["page"]
                        and ev["time"] - last_kept_click["time"] <= repeat):
                    continue
                last_kept_click = ev
            filtered.append(ev)

        # Form sessions.
        cur = None  # dict with start, end, clicks, source, first_click_time, last_time
        for ev in filtered:
            t = ev["time"]
            if cur is not None:
                ended = False
                if t - cur["last_time"] >= idle:
                    ended = True
                elif t - cur["first_click"] > max_length:
                    ended = True
                elif cur["leave"]:
                    ended = True
                elif ev["type"] == "click" and ev["source"] is not None \
                        and cur["source"] is not None and ev["source"] != cur["source"]:
                    ended = True
                if ended:
                    sessions.append(cur)
                    cur = None
            if cur is None:
                if ev["type"] == "click":
                    cur = {
                        "user": user,
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": ev["source"],
                        "first_click": t,
                        "last_time": t,
                        "last_click": t,
                        "leave": False,
                    }
                # ping or leave with no open session: ignored
                continue
            # Add event to open session.
            cur["last_time"] = t
            if ev["type"] == "click":
                cur["clicks"] += 1
                cur["end"] = t
                cur["last_click"] = t
                if cur["source"] is None and ev["source"] is not None:
                    cur["source"] = ev["source"]
            elif ev["type"] == "leave":
                cur["leave"] = True
                cur["end"] = t
        if cur is not None:
            sessions.append(cur)

    # Build output.
    out_sessions = []
    for s in sessions:
        out_sessions.append({
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"],
        })
    # Sort by start, then user; stable keeps per-user began order.
    out_sessions.sort(key=lambda s: (s["start"], s["user"]))

    multi = [s["end"] - s["start"] for s in out_sessions if s["clicks"] >= 2]
    if multi:
        total = sum(multi)
        n = len(multi)
        average = (2 * total + n) // (2 * n)  # round half up
    else:
        average = None

    return {"sessions": out_sessions, "average": average, "left_out": left_out}
