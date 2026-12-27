def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    n = len(events)
    # add original index for stable ordering
    indexed = [(e, i) for i, e in enumerate(events)]
    # sort by time, then by original order
    indexed.sort(key=lambda p: (p[0]["time"], p[1]))

    # Assign users to events without one
    # "An event without a user belongs to the user of the next event after it on the same device that has one"
    # Need to process per device, in time order (with tie-break by listed order)
    device_events = {}
    for e, i in indexed:
        dev = e["device"]
        device_events.setdefault(dev, []).append((e, i))

    # for each device, events are in order (already sorted by time/index)
    # find next event on same device with a user, assign
    left_out = 0
    resolved_user = [None] * n  # by original index

    for dev, evs in device_events.items():
        # evs in time order
        m = len(evs)
        next_user = None
        # go from end to start
        for idx in range(m - 1, -1, -1):
            e, orig_i = evs[idx]
            if e["user"] is not None:
                resolved_user[orig_i] = e["user"]
                next_user = e["user"]
            else:
                if next_user is not None:
                    resolved_user[orig_i] = next_user
                else:
                    resolved_user[orig_i] = None  # left out

    # Now build list of events with resolved user, in global time order
    all_events = []
    for e, i in indexed:
        u = resolved_user[i]
        if u is None:
            left_out += 1
            continue
        all_events.append({
            "time": e["time"],
            "device": e["device"],
            "user": u,
            "type": e["type"],
            "page": e["page"],
            "source": e["source"],
            "orig_index": i,
        })

    # Group by user
    user_events = {}
    for e in all_events:
        user_events.setdefault(e["user"], []).append(e)

    # each user's events already in global time order since all_events was built in that order

    sessions = []  # list of dicts: user, start, end, clicks, source

    for user, evs in user_events.items():
        # Step 1: remove repeated clicks
        # go through clicks in order, track last kept click (page, time)
        kept_events = []
        last_kept_click_page = None
        last_kept_click_time = None
        for e in evs:
            if e["type"] == "click":
                if (last_kept_click_page is not None and
                        e["page"] == last_kept_click_page and
                        e["time"] - last_kept_click_time <= repeat):
                    # remove this click
                    continue
                else:
                    kept_events.append(e)
                    last_kept_click_page = e["page"]
                    last_kept_click_time = e["time"]
            else:
                kept_events.append(e)

        # Step 2: form sessions
        open_session = None  # dict with start, end, clicks, source, last_event_time, first_click_time, has_leave

        def close_session():
            nonlocal open_session
            if open_session is not None:
                sessions.append({
                    "user": user,
                    "start": open_session["start"],
                    "end": open_session["end"],
                    "clicks": open_session["clicks"],
                    "source": open_session["source"],
                })
                open_session = None

        for e in kept_events:
            t = e["time"]
            etype = e["type"]

            if open_session is not None:
                # check if session has ended before this event
                ended = False
                if t - open_session["last_event_time"] >= idle:
                    ended = True
                if t - open_session["first_click_time"] > max_length:
                    ended = True
                if open_session["has_leave"]:
                    ended = True
                # also check source conflict for clicks
                if not ended and etype == "click":
                    if e["source"] is not None and open_session["source"] is not None and e["source"] != open_session["source"]:
                        ended = True

                if ended:
                    close_session()

            if open_session is None:
                if etype == "click":
                    open_session = {
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": e["source"],
                        "last_event_time": t,
                        "first_click_time": t,
                        "has_leave": False,
                    }
                else:
                    # ping or leave with no open session - ignored
                    pass
            else:
                # belongs to open session
                if etype == "click":
                    open_session["clicks"] += 1
                    open_session["end"] = t
                    open_session["last_event_time"] = t
                    if open_session["source"] is None and e["source"] is not None:
                        open_session["source"] = e["source"]
                elif etype == "leave":
                    open_session["end"] = t
                    open_session["last_event_time"] = t
                    open_session["has_leave"] = True
                elif etype == "ping":
                    open_session["last_event_time"] = t
                    # doesn't move end

        close_session()

    # Sort sessions by start, then user, then original order (stable)
    # We need to track insertion order per (start,user) group - since sessions list built in order of 
    # user_events dict iteration then within user in time order, we need stable sort by (start, user)
    # Python's sort is stable, so sort by key (start, user) preserves relative order for same key
    sessions.sort(key=lambda s: (s["start"], s["user"]))

    # Compute average
    total_len = 0
    count = 0
    for s in sessions:
        if s["clicks"] >= 2:
            total_len += (s["end"] - s["start"])
            count += 1

    if count == 0:
        average = None
    else:
        # round to nearest, half rounds up
        # total_len / count, round half up
        from decimal import Decimal, ROUND_HALF_UP
        avg_dec = Decimal(total_len) / Decimal(count)
        average = int(avg_dec.to_integral_value(rounding=ROUND_HALF_UP))

    output_sessions = []
    for s in sessions:
        output_sessions.append({
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"],
        })

    return {
        "sessions": output_sessions,
        "average": average,
        "left_out": left_out,
    }
