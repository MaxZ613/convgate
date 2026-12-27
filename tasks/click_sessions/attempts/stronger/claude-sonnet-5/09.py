def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    n = len(events)
    indexed = list(range(n))

    # stable sort by time, preserving list order for ties
    indexed.sort(key=lambda i: events[i]["time"])

    # Assign users: an event without a user belongs to the user of the next
    # event after it on the same device that has one.
    # Process per device, in order, from the end.
    device_events = {}  # device -> list of (orig_index) in time order
    for idx in indexed:
        ev = events[idx]
        dev = ev["device"]
        device_events.setdefault(dev, []).append(idx)

    assigned_user = [None] * n
    left_out = 0

    for dev, idxs in device_events.items():
        # idxs in time order already (since indexed is sorted)
        next_user = None
        # go from last to first
        for idx in reversed(idxs):
            ev = events[idx]
            if ev["user"] is not None:
                next_user = ev["user"]
                assigned_user[idx] = ev["user"]
            else:
                if next_user is not None:
                    assigned_user[idx] = next_user
                else:
                    assigned_user[idx] = None  # left out

    # Count left out and build per-user event lists (in time order)
    user_events = {}  # user -> list of indices in time order
    for idx in indexed:
        u = assigned_user[idx]
        if u is None:
            left_out += 1
        else:
            user_events.setdefault(u, []).append(idx)

    sessions = []  # list of dicts

    for user, idxs in user_events.items():
        # idxs already in time order (since indexed preserved order, and we appended in that order)
        # Step 1: remove repeated clicks
        kept_events = []  # list of idx, filtered
        last_kept_click_page = None
        last_kept_click_time = None

        for idx in idxs:
            ev = events[idx]
            if ev["type"] == "click":
                page = ev["page"]
                t = ev["time"]
                if (last_kept_click_page is not None and 
                    page == last_kept_click_page and 
                    t - last_kept_click_time <= repeat):
                    # remove this click
                    continue
                else:
                    kept_events.append(idx)
                    last_kept_click_page = page
                    last_kept_click_time = t
            else:
                kept_events.append(idx)

        # Step 2: form sessions
        # session state
        cur_session = None  # dict with start, end, clicks, source, first_click_time, last_event_time, has_leave

        def close_session(s):
            if s is not None:
                sessions.append(s)

        for idx in kept_events:
            ev = events[idx]
            t = ev["time"]
            etype = ev["type"]

            if cur_session is not None:
                # check if session has ended before this event
                ended = False
                if t - cur_session["last_event_time"] >= idle:
                    ended = True
                if t - cur_session["first_click_time"] > max_length:
                    ended = True
                if cur_session["has_leave"]:
                    ended = True
                # click causing source mismatch
                if not ended and etype == "click":
                    src = ev["source"]
                    if src is not None and cur_session["source"] is not None and src != cur_session["source"]:
                        ended = True

                if ended:
                    close_session(cur_session)
                    cur_session = None

            if etype == "click":
                if cur_session is None:
                    # begin new session
                    cur_session = {
                        "user": user,
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": ev["source"],
                        "first_click_time": t,
                        "last_event_time": t,
                        "has_leave": False,
                    }
                else:
                    # belongs to open session
                    cur_session["clicks"] += 1
                    cur_session["end"] = t
                    cur_session["last_event_time"] = t
                    if cur_session["source"] is None and ev["source"] is not None:
                        cur_session["source"] = ev["source"]
            else:
                # ping or leave
                if cur_session is not None:
                    # belongs to open session (already checked not ended)
                    cur_session["last_event_time"] = t
                    if etype == "leave":
                        cur_session["has_leave"] = True
                        cur_session["end"] = t
                    # ping doesn't move end
                else:
                    # ignored
                    pass

        close_session(cur_session)

    # sort sessions
    # need stable order: by start, then user, then original order of beginning
    # Since we process per user in order, and append in order they begin,
    # sessions list for a user is already in order of beginning.
    # Now do a stable sort by (start, user)
    sessions_sorted = sorted(sessions, key=lambda s: (s["start"], s["user"]))

    # compute average
    total = 0
    count = 0
    for s in sessions_sorted:
        if s["clicks"] >= 2:
            total += (s["end"] - s["start"])
            count += 1

    if count == 0:
        average = None
    else:
        # round half up
        import math
        avg = total / count
        average = math.floor(avg + 0.5)

    result_sessions = []
    for s in sessions_sorted:
        result_sessions.append({
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"],
        })

    return {
        "sessions": result_sessions,
        "average": average,
        "left_out": left_out,
    }
