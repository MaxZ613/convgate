def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    # Assign index to preserve original order for stable sorting
    indexed = list(enumerate(events))

    # Sort by time, then by original listed order
    indexed.sort(key=lambda x: (x[1]["time"], x[0]))

    # Assign users: event without user belongs to user of next event after it
    # on same device that has a user.
    n = len(indexed)
    # For each device, we need to find for each event without user, the next event
    # (in time order) on same device with a user.
    device_events = {}
    for pos, (orig_idx, ev) in enumerate(indexed):
        device_events.setdefault(ev["device"], []).append(pos)

    assigned_user = [None] * n
    left_out = 0

    for dev, positions in device_events.items():
        # positions are indices into `indexed`, in time order already since indexed is sorted
        # go from the end, track next user seen
        next_user = None
        for pos in reversed(positions):
            orig_idx, ev = indexed[pos]
            if ev["user"] is not None:
                assigned_user[pos] = ev["user"]
                next_user = ev["user"]
            else:
                assigned_user[pos] = next_user

    # Build list of events with assigned user, count left out
    user_events = []  # list of (pos, ev, user)
    for pos, (orig_idx, ev) in enumerate(indexed):
        u = assigned_user[pos]
        if u is None:
            left_out += 1
        else:
            user_events.append((pos, ev, u))

    # Group by user, preserving order (pos order = time order with tie-break by orig order)
    by_user = {}
    for pos, ev, u in user_events:
        by_user.setdefault(u, []).append(ev)

    # For each user, remove repeated clicks
    sessions = []  # each: dict with user, start, end, clicks, source

    for user, evs in by_user.items():
        # evs already in correct order (time, then original order)
        # Remove repeated clicks
        filtered = []
        last_kept_click = None  # (page, time)
        for ev in evs:
            if ev["type"] == "click":
                if last_kept_click is not None:
                    last_page, last_time = last_kept_click
                    if ev["page"] == last_page and ev["time"] - last_time <= repeat:
                        # removed
                        continue
                last_kept_click = (ev["page"], ev["time"])
                filtered.append(ev)
            else:
                filtered.append(ev)

        # Now build sessions
        # session state: start_time, first_click_time, last_event_time, end_time, clicks, source, ended (bool)
        cur = None  # dict for current open session

        def close_session(cur):
            if cur is not None:
                sessions.append({
                    "user": user,
                    "start": cur["start"],
                    "end": cur["end"],
                    "clicks": cur["clicks"],
                    "source": cur["source"],
                })

        for ev in filtered:
            t = ev["time"]
            typ = ev["type"]

            if cur is not None:
                # check if session has ended before this event
                ended = False
                if cur["has_leave"]:
                    ended = True
                elif t - cur["last_event_time"] >= idle:
                    ended = True
                elif t - cur["first_click_time"] > max_length:
                    ended = True
                elif typ == "click" and ev["source"] is not None and cur["source"] is not None and ev["source"] != cur["source"]:
                    ended = True

                if ended:
                    close_session(cur)
                    cur = None

            if typ == "click":
                if cur is None:
                    # start new session
                    cur = {
                        "start": t,
                        "first_click_time": t,
                        "last_event_time": t,
                        "end": t,
                        "clicks": 1,
                        "source": ev["source"],
                        "has_leave": False,
                    }
                else:
                    # belongs to open session
                    cur["last_event_time"] = t
                    cur["end"] = t
                    cur["clicks"] += 1
                    if cur["source"] is None and ev["source"] is not None:
                        cur["source"] = ev["source"]
            else:
                # ping or leave
                if cur is not None:
                    cur["last_event_time"] = t
                    if typ == "leave":
                        cur["has_leave"] = True
                        cur["end"] = t
                # else ignored

        # close any open session at the end
        close_session(cur)

    # Sort sessions by start, then by user (char by char), then by original order (stable)
    # We need to track original relative order among same user+start for stability.
    # Since we appended sessions in the order they were created per user, and users processed
    # in dict order - need stable sort using index.
    for i, s in enumerate(sessions):
        s["_idx"] = i

    sessions.sort(key=lambda s: (s["start"], s["user"], s["_idx"]))

    for s in sessions:
        del s["_idx"]

    # Compute average
    lengths = []
    for s in sessions:
        if s["clicks"] >= 2:
            lengths.append(s["end"] - s["start"])

    if lengths:
        total = sum(lengths)
        count = len(lengths)
        # round half up
        import math
        avg = (total * 2 + count) // (2 * count) if total >= 0 else None
        # proper rounding half up for non-negative
        q, r = divmod(total, count)
        if 2 * r >= count:
            avg = q + 1
        else:
            avg = q
    else:
        avg = None

    return {
        "sessions": sessions,
        "average": avg,
        "left_out": left_out,
    }
