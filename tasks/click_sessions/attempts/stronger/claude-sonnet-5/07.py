def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    n = len(events)
    # stable order by time, preserving list order for ties
    indexed = list(range(n))
    indexed.sort(key=lambda i: events[i]["time"])

    # Assign users: event without user belongs to user of next event after it
    # on the same device that has one.
    # Process per device, in time order (as given by indexed, filtered by device)
    by_device = {}
    for idx in indexed:
        ev = events[idx]
        by_device.setdefault(ev["device"], []).append(idx)

    assigned_user = [None] * n
    left_out = 0

    for device, idx_list in by_device.items():
        # idx_list is in time order already (subsequence of indexed)
        # find next event after it (in this list) that has a user
        next_user = None
        # iterate from the end
        for idx in reversed(idx_list):
            ev = events[idx]
            if ev["user"] is not None:
                next_user = ev["user"]
                assigned_user[idx] = ev["user"]
            else:
                assigned_user[idx] = next_user

    # Now count left_out: events with assigned_user None
    for idx in indexed:
        if assigned_user[idx] is None:
            left_out += 1

    # Group events by user, in time order (global order via indexed)
    by_user = {}
    for idx in indexed:
        u = assigned_user[idx]
        if u is None:
            continue
        by_user.setdefault(u, []).append(idx)

    sessions = []  # each: dict with user, start, end, clicks, source

    for user, idx_list in by_user.items():
        # idx_list already in time order (subsequence of indexed, stable)
        # Step 1: remove repeated clicks
        # go through clicks in order; a click is removed if last kept click
        # of that user is on same page and at most `repeat` seconds earlier
        filtered_idx = []
        last_kept_click_time = None
        last_kept_click_page = None
        for idx in idx_list:
            ev = events[idx]
            if ev["type"] == "click":
                if (last_kept_click_page == ev["page"] and
                        last_kept_click_time is not None and
                        ev["time"] - last_kept_click_time <= repeat):
                    # remove this click
                    continue
                else:
                    filtered_idx.append(idx)
                    last_kept_click_time = ev["time"]
                    last_kept_click_page = ev["page"]
            else:
                filtered_idx.append(idx)

        # Step 2: form sessions
        # session state
        cur = None  # dict with first_click_time, last_event_time, start, end, clicks, source, has_leave

        def close_session(cur):
            if cur is not None:
                sessions.append({
                    "user": user,
                    "start": cur["start"],
                    "end": cur["end"],
                    "clicks": cur["clicks"],
                    "source": cur["source"],
                })

        for idx in filtered_idx:
            ev = events[idx]
            t = ev["time"]
            etype = ev["type"]

            if cur is not None:
                # check if session has ended before this event
                ended = False
                if t - cur["last_event_time"] >= idle:
                    ended = True
                if t - cur["first_click_time"] > max_length:
                    ended = True
                if cur["has_leave"]:
                    ended = True
                # click with differing source also ends session
                if not ended and etype == "click":
                    ev_source = ev["source"]
                    if ev_source is not None and cur["source"] is not None and ev_source != cur["source"]:
                        ended = True

                if ended:
                    close_session(cur)
                    cur = None

            if cur is None:
                if etype == "click":
                    cur = {
                        "first_click_time": t,
                        "last_event_time": t,
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": ev["source"],
                        "has_leave": False,
                    }
                else:
                    # ping or leave with no open session - ignored
                    continue
            else:
                # belongs to open session
                if etype == "click":
                    cur["clicks"] += 1
                    cur["end"] = t
                    cur["last_event_time"] = t
                    if cur["source"] is None and ev["source"] is not None:
                        cur["source"] = ev["source"]
                elif etype == "ping":
                    cur["last_event_time"] = t
                    # doesn't move end
                elif etype == "leave":
                    cur["last_event_time"] = t
                    cur["end"] = t
                    cur["has_leave"] = True
                    # leave ends the session - but per spec, session ends when
                    # it "contains a leave" - this check happens for next event
                    # but if no next event, session should still be closed at end
                    # we'll handle this by closing immediately after processing
                    # Actually let's check behavior: a session "has ended before
                    # an event if ... contains a leave". So after a leave, the
                    # very next event would trigger closure. But if this is the
                    # last event for this user, we need to still close it at the end.

        if cur is not None:
            close_session(cur)

    # Sort sessions by start, then user, preserving original relative order for same user
    # We need stable sort: Python's sort is stable, so sort by (start, user) only,
    # since we already appended in order per user per session (time order).
    sessions.sort(key=lambda s: (s["start"], s["user"]))

    # Compute average
    lengths = []
    for s in sessions:
        if s["clicks"] >= 2:
            lengths.append(s["end"] - s["start"])

    if lengths:
        total = sum(lengths)
        count = len(lengths)
        # round to nearest, half rounds up
        import math
        avg = math.floor(total / count + 0.5)
    else:
        avg = None

    return {
        "sessions": sessions,
        "average": avg,
        "left_out": left_out,
    }
