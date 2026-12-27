def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    n = len(events)
    # stable order index to preserve "as listed" order for same time
    indexed = list(range(n))
    indexed.sort(key=lambda i: events[i]["time"])

    # Assign users: event without user gets user of next event after it on same device that has one
    # Process per device, in time order (with listed order tiebreak)
    device_events = {}
    for i in indexed:
        e = events[i]
        dev = e["device"]
        device_events.setdefault(dev, []).append(i)

    assigned_user = [None] * n
    left_out = 0

    for dev, idxs in device_events.items():
        # idxs already in time order
        next_user = None
        # go from last to first
        for i in reversed(idxs):
            e = events[i]
            if e["user"] is not None:
                assigned_user[i] = e["user"]
                next_user = e["user"]
            else:
                if next_user is not None:
                    assigned_user[i] = next_user
                else:
                    assigned_user[i] = None  # left out

    # Count left out and build per-user event lists
    user_events = {}
    for i in indexed:
        u = assigned_user[i]
        if u is None:
            left_out += 1
            continue
        user_events.setdefault(u, []).append(i)

    # user_events[u] is in time order already (since indexed is sorted by time, and we appended in that order)

    sessions = []  # list of dicts

    for user, idxs in user_events.items():
        # Remove repeated clicks
        kept = []
        last_click_page = None
        last_click_time = None
        filtered_idxs = []
        for i in idxs:
            e = events[i]
            if e["type"] == "click":
                if (last_click_page is not None and e["page"] == last_click_page
                        and last_click_time is not None and e["time"] - last_click_time <= repeat):
                    # removed
                    continue
                else:
                    last_click_page = e["page"]
                    last_click_time = e["time"]
                    filtered_idxs.append(i)
            else:
                filtered_idxs.append(i)

        # Now form sessions
        # session state: start, end, clicks, source, first_click_time, last_event_time, has_leave, open
        cur = None  # dict with keys: start, end, clicks, source, first_time, last_time, open

        def close_session(s):
            if s is not None:
                sessions.append(s)

        for i in filtered_idxs:
            e = events[i]
            t = e["time"]
            etype = e["type"]

            if cur is not None and cur["open"]:
                # check if session has ended before this event
                ended = False
                if t - cur["last_time"] >= idle:
                    ended = True
                if t - cur["first_time"] > max_length:
                    ended = True
                if cur["has_leave"]:
                    ended = True
                if not ended and etype == "click":
                    src = e["source"]
                    if src is not None and cur["source"] is not None and src != cur["source"]:
                        ended = True
                if ended:
                    close_session(cur)
                    cur = None

            if etype == "click":
                if cur is None or not cur["open"]:
                    # start new session
                    cur = {
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": e["source"],
                        "first_time": t,
                        "last_time": t,
                        "has_leave": False,
                        "open": True,
                        "user": user,
                    }
                else:
                    # belongs to current session
                    cur["clicks"] += 1
                    cur["end"] = t
                    cur["last_time"] = t
                    if cur["source"] is None and e["source"] is not None:
                        cur["source"] = e["source"]
            else:
                # ping or leave
                if cur is not None and cur["open"]:
                    cur["last_time"] = t
                    if etype == "leave":
                        cur["end"] = t
                        cur["has_leave"] = True
                        # session ends now (contains a leave) - but per rules,
                        # the ending is detected "before next event"; here we mark it,
                        # and it will be closed before the next event, or at the end of processing.
                # else ignored

        close_session(cur)

    # Build output sessions
    out_sessions = []
    total_len = 0
    count_avg = 0
    for s in sessions:
        out_sessions.append({
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"],
        })
        if s["clicks"] >= 2:
            total_len += (s["end"] - s["start"])
            count_avg += 1

    out_sessions.sort(key=lambda s: (s["start"], s["user"]))

    if count_avg == 0:
        average = None
    else:
        # round half up
        q, r = divmod(total_len, count_avg)
        if 2 * r >= count_avg:
            average = q + 1
        else:
            average = q

    return {
        "sessions": out_sessions,
        "average": average,
        "left_out": left_out,
    }
