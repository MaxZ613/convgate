def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    n = len(events)
    # attach original index for stable ordering
    indexed = list(enumerate(events))
    
    # Step 1: assign users to events without one
    # group by device, keep order by (time, original index)
    by_device = {}
    for idx, e in indexed:
        by_device.setdefault(e["device"], []).append(idx)
    
    for dev, idxs in by_device.items():
        idxs.sort(key=lambda i: (events[i]["time"], i))
        # go from end to start, track next known user
        next_user = None
        for i in reversed(idxs):
            e = events[i]
            if e["user"] is not None:
                next_user = e["user"]
            else:
                e["_assigned_user"] = next_user
    
    for idx, e in indexed:
        if "_assigned_user" not in e:
            e["_assigned_user"] = e["user"]
    
    left_out = 0
    valid_events = []
    for idx, e in indexed:
        if e["_assigned_user"] is None:
            left_out += 1
        else:
            valid_events.append((idx, e))
    
    # Step 2: group by user, sort by (time, original index)
    by_user = {}
    for idx, e in valid_events:
        by_user.setdefault(e["_assigned_user"], []).append((idx, e))
    
    for u in by_user:
        by_user[u].sort(key=lambda t: (t[1]["time"], t[0]))
    
    sessions_out = []
    
    for user, evs in by_user.items():
        # Step 2a: remove repeated clicks
        filtered = []
        last_kept_click = None  # (time, page)
        for idx, e in evs:
            if e["type"] == "click":
                if (last_kept_click is not None and
                    e["page"] == last_kept_click[1] and
                    e["time"] - last_kept_click[0] <= repeat):
                    # removed
                    continue
                else:
                    last_kept_click = (e["time"], e["page"])
                    filtered.append(e)
            else:
                filtered.append(e)
        
        # Step 3: build sessions
        session = None  # dict with start, end, clicks, source, last_event_time, first_click_time, ended
        
        def close_session(s):
            if s is not None:
                sessions_out.append({
                    "user": user,
                    "start": s["start"],
                    "end": s["end"],
                    "clicks": s["clicks"],
                    "source": s["source"]
                })
        
        for e in filtered:
            t = e["time"]
            typ = e["type"]
            
            if session is not None:
                # check if session has ended before this event
                ended = False
                if session["has_leave"]:
                    ended = True
                elif t - session["last_time"] >= idle:
                    ended = True
                elif t - session["first_click_time"] > max_length:
                    ended = True
                
                if not ended and typ == "click":
                    # check source conflict
                    src = e["source"]
                    if src is not None and session["source"] is not None and src != session["source"]:
                        ended = True
                
                if ended:
                    close_session(session)
                    session = None
            
            if typ == "click":
                if session is None:
                    session = {
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": e["source"],
                        "last_time": t,
                        "first_click_time": t,
                        "has_leave": False
                    }
                else:
                    session["clicks"] += 1
                    session["end"] = t
                    session["last_time"] = t
                    if session["source"] is None and e["source"] is not None:
                        session["source"] = e["source"]
            else:
                # ping or leave
                if session is not None:
                    session["last_time"] = t
                    if typ == "leave":
                        session["has_leave"] = True
                        session["end"] = t
                # else ignored
        
        close_session(session)
    
    # sort sessions
    # need stable order: by start, then user, then order they began
    # We'll track an order index per session as we appended them (already in order per user,
    # and we process users in dict order - but need global order preserved for "order they began" tie-break)
    
    # Let's redo with explicit order tracking
    for i, s in enumerate(sessions_out):
        s["_order"] = i
    
    sessions_out.sort(key=lambda s: (s["start"], s["user"], s["_order"]))
    
    total_len = 0
    count = 0
    result_sessions = []
    for s in sessions_out:
        result_sessions.append({
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"]
        })
        if s["clicks"] >= 2:
            total_len += (s["end"] - s["start"])
            count += 1
    
    if count == 0:
        average = None
    else:
        # round half up
        import math
        q, r = divmod(total_len, count)
        if 2 * r >= count:
            q += 1
        average = q
    
    return {
        "sessions": result_sessions,
        "average": average,
        "left_out": left_out
    }
