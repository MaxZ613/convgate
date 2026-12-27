def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    n = len(events)
    # add original index for stable ordering on same time
    indexed = list(enumerate(events))
    # sort by time, then by original order
    indexed.sort(key=lambda x: (x[1]["time"], x[0]))

    # Assign users to events without one.
    # "An event without a user belongs to the user of the next event after it on the same device that has one"
    # Need order by time (with tie order as listed) per device, then propagate backward.
    # Group indices by device in sorted order
    from collections import defaultdict
    device_events = defaultdict(list)
    for idx, ev in indexed:
        device_events[ev["device"]].append(idx)

    user_of = {}  # idx -> user (resolved) or None if left out
    left_out = 0

    for device, idxs in device_events.items():
        # idxs are in time order (since indexed sorted, and we appended in that order)
        # go from end to start, track next known user
        next_user = None
        for idx in reversed(idxs):
            ev = events[idx]
            if ev["user"] is not None:
                next_user = ev["user"]
                user_of[idx] = ev["user"]
            else:
                if next_user is not None:
                    user_of[idx] = next_user
                else:
                    user_of[idx] = None

    # count left out
    for idx in range(n):
        if user_of.get(idx) is None:
            left_out += 1

    # Group events by user, preserving overall sorted order (by time, then original index)
    user_events = defaultdict(list)
    for idx, ev in indexed:
        u = user_of.get(idx)
        if u is not None:
            user_events[u].append(ev)

    all_sessions = []

    for user, evs in user_events.items():
        # Remove repeated clicks
        # go through clicks in order, keep track of last kept click (page, time)
        filtered = []
        last_kept_click = None  # (page, time)
        for ev in evs:
            if ev["type"] == "click":
                if last_kept_click is not None:
                    last_page, last_time = last_kept_click
                    if ev["page"] == last_page and ev["time"] - last_time <= repeat:
                        # remove this click
                        continue
                last_kept_click = (ev["page"], ev["time"])
                filtered.append(ev)
            else:
                filtered.append(ev)

        # Now form sessions
        # session state: start_time, first_click_time, last_event_time, end_time, clicks count, source, has_leave
        sessions = []
        current = None  # dict with keys: start, last_event_time, end, clicks, source, ended

        def close_session(sess):
            sessions.append(sess)

        for ev in filtered:
            t = ev["time"]
            etype = ev["type"]

            if current is not None:
                # check if session has ended before this event
                ended = False
                if t - current["last_event_time"] >= idle:
                    ended = True
                if t - current["first_click_time"] > max_length:
                    ended = True
                if current["has_leave"]:
                    ended = True
                # check source conflict only for clicks
                if not ended and etype == "click":
                    if ev["source"] is not None and current["source"] is not None and ev["source"] != current["source"]:
                        ended = True

                if ended:
                    close_session(current)
                    current = None

            if etype == "click":
                if current is None:
                    # start new session
                    current = {
                        "start": t,
                        "first_click_time": t,
                        "last_event_time": t,
                        "end": t,
                        "clicks": 1,
                        "source": ev["source"],
                        "has_leave": False,
                        "user": user,
                    }
                else:
                    # belongs to current session
                    current["last_event_time"] = t
                    current["end"] = t
                    current["clicks"] += 1
                    if current["source"] is None and ev["source"] is not None:
                        current["source"] = ev["source"]
            elif etype == "ping":
                if current is not None:
                    current["last_event_time"] = t
                    # doesn't move end
                else:
                    pass  # ignored
            elif etype == "leave":
                if current is not None:
                    current["last_event_time"] = t
                    current["end"] = t
                    current["has_leave"] = True
                else:
                    pass  # ignored

        if current is not None:
            close_session(current)

        all_sessions.extend(sessions)

    # Build output sessions
    output_sessions = []
    total_length = 0
    count_for_avg = 0
    for sess in all_sessions:
        output_sessions.append({
            "user": sess["user"],
            "start": sess["start"],
            "end": sess["end"],
            "clicks": sess["clicks"],
            "source": sess["source"],
        })
        if sess["clicks"] >= 2:
            length = sess["end"] - sess["start"]
            total_length += length
            count_for_avg += 1

    if count_for_avg > 0:
        # round to nearest, half rounds up
        import math
        avg = math.floor(total_length / count_for_avg + 0.5)
    else:
        avg = None

    # sort sessions
    # by start, then by user (char by char by code = standard string comparison), then by original order of begin
    # We need stable sort preserving relative order for same user & start (order in which they began)
    # Since all_sessions was built in order of processing (grouped by user, in order of time), 
    # we need overall order combining users. Let's add an index to preserve stable original creation order per (start,user)
    
    indexed_sessions = list(enumerate(output_sessions))
    indexed_sessions.sort(key=lambda x: (x[1]["start"], x[1]["user"], x[0]))
    final_sessions = [s for _, s in indexed_sessions]

    return {
        "sessions": final_sessions,
        "average": avg,
        "left_out": left_out,
    }
