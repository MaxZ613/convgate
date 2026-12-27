def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    n = len(events)
    # stable order by time, preserving listed order for ties
    indexed = list(range(n))
    indexed.sort(key=lambda i: events[i]["time"])

    # Assign users: event without user belongs to user of next event after it
    # on same device that has a user.
    # Process per device, in time order (as given by indexed, filtered by device)
    by_device = {}
    for idx in indexed:
        ev = events[idx]
        dev = ev["device"]
        by_device.setdefault(dev, []).append(idx)

    assigned_user = {}  # idx -> user or None (None means left out)
    left_out = 0

    for dev, idxs in by_device.items():
        # idxs already in time order (since indexed is sorted and we appended in that order)
        # go backwards, track next known user
        next_user = None
        for idx in reversed(idxs):
            ev = events[idx]
            u = ev["user"]
            if u is not None:
                assigned_user[idx] = u
                next_user = u
            else:
                if next_user is not None:
                    assigned_user[idx] = next_user
                else:
                    assigned_user[idx] = None

    # Count left out and group remaining events by user, keeping time order
    by_user = {}
    for idx in indexed:
        u = assigned_user[idx]
        if u is None:
            left_out += 1
        else:
            by_user.setdefault(u, []).append(idx)

    all_sessions = []

    for user, idxs in by_user.items():
        # idxs are in time order already (since indexed was sorted and we iterate in that order)
        # Step 1: remove repeated clicks
        kept_events = []  # list of (idx, ev) that survive repeat-removal, in time order
        last_kept_click_page = None
        last_kept_click_time = None
        for idx in idxs:
            ev = events[idx]
            if ev["type"] == "click":
                if (last_kept_click_page is not None and
                    ev["page"] == last_kept_click_page and
                    ev["time"] - last_kept_click_time <= repeat):
                    # remove this click
                    continue
                else:
                    kept_events.append(idx)
                    last_kept_click_page = ev["page"]
                    last_kept_click_time = ev["time"]
            else:
                kept_events.append(idx)

        # Step 2: form sessions
        session = None  # dict with start, end, clicks, source, last_event_time, first_click_time, has_leave

        for idx in kept_events:
            ev = events[idx]
            t = ev["time"]
            etype = ev["type"]

            if session is not None:
                # check if session has ended before this event
                ended = False
                if t - session["last_time"] >= idle:
                    ended = True
                if t - session["first_click_time"] > max_length:
                    ended = True
                if session["has_leave"]:
                    ended = True
                # click ending due to source mismatch
                if not ended and etype == "click":
                    src = ev["source"]
                    if src is not None and session["source"] is not None and src != session["source"]:
                        ended = True

                if ended:
                    all_sessions.append(session)
                    session = None

            if etype == "click":
                if session is None:
                    # start new session
                    session = {
                        "user": user,
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": ev["source"],
                        "last_time": t,
                        "first_click_time": t,
                        "has_leave": False,
                    }
                else:
                    session["clicks"] += 1
                    session["end"] = t
                    session["last_time"] = t
                    if session["source"] is None and ev["source"] is not None:
                        session["source"] = ev["source"]
            elif etype == "ping":
                if session is not None:
                    session["last_time"] = t
                # else ignored
            elif etype == "leave":
                if session is not None:
                    session["last_time"] = t
                    session["end"] = t
                    session["has_leave"] = True
                # else ignored

        if session is not None:
            all_sessions.append(session)

    # Build output sessions
    output_sessions = []
    total_length = 0
    count_for_avg = 0
    for s in all_sessions:
        output_sessions.append({
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"],
        })
        if s["clicks"] >= 2:
            total_length += (s["end"] - s["start"])
            count_for_avg += 1

    # sort by start, then user, then original order (stable)
    # We need original order preservation - use stable sort with key only on start,user
    output_sessions_with_idx = list(enumerate(output_sessions))
    output_sessions_with_idx.sort(key=lambda p: (p[1]["start"], p[1]["user"], p[0]))
    output_sessions = [p[1] for p in output_sessions_with_idx]

    if count_for_avg == 0:
        average = None
    else:
        # round half up
        from decimal import Decimal, ROUND_HALF_UP
        avg_val = Decimal(total_length) / Decimal(count_for_avg)
        average = int(avg_val.quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    return {
        "sessions": output_sessions,
        "average": average,
        "left_out": left_out,
    }
