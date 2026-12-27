def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    n = len(events)
    # attach original index to preserve order for ties
    indexed = list(enumerate(events))

    # Resolve users: for events without user, find next event on same device (by time, then list order) that has a user
    # Build per-device list of (time, index, event) sorted by time then index
    device_events = {}
    for idx, ev in indexed:
        dev = ev["device"]
        device_events.setdefault(dev, []).append((ev["time"], idx, ev))

    for dev in device_events:
        device_events[dev].sort(key=lambda x: (x[0], x[1]))

    # For each event without a user, find next event on same device (in sorted order) with a user
    resolved_user = [None] * n
    left_out = 0

    for dev, lst in device_events.items():
        m = len(lst)
        # find next user to the right for each position
        next_user = None
        for i in range(m - 1, -1, -1):
            t, idx, ev = lst[i]
            if ev["user"] is not None:
                resolved_user[idx] = ev["user"]
                next_user = ev["user"]
            else:
                resolved_user[idx] = next_user

    # Count left out and build list of (time, idx, event, user) for events with resolved user
    valid_events = []
    for idx, ev in indexed:
        u = resolved_user[idx]
        if u is None:
            left_out += 1
        else:
            valid_events.append((ev["time"], idx, ev, u))

    # Group by user
    by_user = {}
    for t, idx, ev, u in valid_events:
        by_user.setdefault(u, []).append((t, idx, ev))

    for u in by_user:
        by_user[u].sort(key=lambda x: (x[0], x[1]))

    all_sessions = []  # list of dicts with start, end, clicks, source, user, start_order (idx of first click for tie-break)

    for user, evs in by_user.items():
        # Remove repeated clicks
        filtered = []
        last_click_page = None
        last_click_time = None
        for t, idx, ev in evs:
            if ev["type"] == "click":
                if (last_click_page is not None and ev["page"] == last_click_page 
                        and last_click_time is not None and t - last_click_time <= repeat):
                    # remove this click
                    continue
                else:
                    filtered.append((t, idx, ev))
                    last_click_page = ev["page"]
                    last_click_time = t
            else:
                filtered.append((t, idx, ev))

        # Form sessions
        open_session = None  # dict with start, last_event_time, first_click_time, clicks, source, end, has_leave, first_idx

        sessions_for_user = []

        def close_session(s):
            sessions_for_user.append(s)

        for t, idx, ev in filtered:
            etype = ev["type"]
            
            if open_session is not None:
                # check if session has ended before this event
                ended = False
                if t - open_session["last_time"] >= idle:
                    ended = True
                if t - open_session["first_click_time"] > max_length:
                    ended = True
                if open_session["has_leave"]:
                    ended = True
                # click with different source
                if not ended and etype == "click":
                    src = ev["source"]
                    if src is not None and open_session["source"] is not None and src != open_session["source"]:
                        ended = True
                
                if ended:
                    close_session(open_session)
                    open_session = None

            if etype == "click":
                if open_session is None:
                    open_session = {
                        "start": t,
                        "first_click_time": t,
                        "last_time": t,
                        "clicks": 1,
                        "source": ev["source"],
                        "end": t,
                        "has_leave": False,
                        "first_idx": idx,
                    }
                else:
                    open_session["clicks"] += 1
                    open_session["last_time"] = t
                    open_session["end"] = t
                    if open_session["source"] is None and ev["source"] is not None:
                        open_session["source"] = ev["source"]
            else:
                # ping or leave
                if open_session is not None:
                    open_session["last_time"] = t
                    if etype == "leave":
                        open_session["has_leave"] = True
                        open_session["end"] = t
                # else ignored

        if open_session is not None:
            close_session(open_session)

        for s in sessions_for_user:
            all_sessions.append({
                "user": user,
                "start": s["start"],
                "end": s["end"],
                "clicks": s["clicks"],
                "source": s["source"],
                "first_idx": s["first_idx"],
            })

    # Sort sessions by start, then user, then original order (first_idx corresponds to order of first click in filtered list which preserves original order)
    # We need "those of the same user stay in the order in which they began" - sessions of the same user with same start sorted by begin order
    # Since we process in order per user, sessions_for_user already in order of occurrence. We'll use a stable sort.
    
    # To maintain stable order among same (start, user), we need an index representing creation order.
    # We'll add a global creation counter.
    
    # Actually let's redo creation order properly by re-collecting with an order counter per user in sequence.
    
    # Since within a user, sessions_for_user already appended in time order (which is same as "order in which they began"),
    # we can use enumerate index within that list combined with sort stability.
    
    # Let's assign a sequence number based on position when appended to all_sessions overall per user groups above.
    # We'll redo: track per user an incrementing counter.
    
    # Simplify: re-sort using a stable sort with key (start, user) - Python's sort is stable, so original relative
    # order (which follows the order of all_sessions construction, user by user, each user's sessions in time order)
    # is preserved for equal keys. But different users interleave based on dict order, that's fine since user differs.
    # For same user same start, within a single user's sessions_for_user list, they're already in correct order (by time).
    # Since all_sessions is built by iterating users and extending with that user's sessions in order, equal (start,user)
    # groups are contiguous and in correct order already before sorting. Stable sort will preserve this.
    
    all_sessions.sort(key=lambda s: (s["start"], s["user"]))

    output_sessions = []
    total_length = 0
    count_avg = 0

    for s in all_sessions:
        output_sessions.append({
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"],
        })
        if s["clicks"] >= 2:
            length = s["end"] - s["start"]
            total_length += length
            count_avg += 1

    if count_avg == 0:
        average = None
    else:
        # round to nearest, half rounds up
        import math
        avg = total_length / count_avg
        average = math.floor(avg + 0.5)

    return {
        "sessions": output_sessions,
        "average": average,
        "left_out": left_out,
    }
