def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    # Sort events by time, preserving original order for ties
    indexed = sorted(enumerate(events), key=lambda x: x[1]["time"])
    
    # Assign users to events
    # Events without user get the next event's user on same device
    # Group by device, find next user for each event without one
    
    # Build device -> list of (original_index, event) sorted by time
    from collections import defaultdict
    
    device_events = defaultdict(list)
    for orig_idx, ev in indexed:
        device_events[ev["device"]].append((orig_idx, ev))
    
    # For each event, determine assigned user
    # event_user[orig_idx] = user or None (left out)
    event_user = {}
    
    for device, devs in device_events.items():
        # devs is sorted by time (since indexed is sorted by time)
        n = len(devs)
        for i, (orig_idx, ev) in enumerate(devs):
            if ev["user"] is not None:
                event_user[orig_idx] = ev["user"]
            else:
                # Find next event on same device with a user
                found = None
                for j in range(i+1, n):
                    if devs[j][1]["user"] is not None:
                        found = devs[j][1]["user"]
                        break
                event_user[orig_idx] = found  # None means left out
    
    # Count left out events
    left_out = sum(1 for orig_idx, ev in indexed if event_user[orig_idx] is None)
    
    # Group events by user (only those with a user)
    user_events = defaultdict(list)
    for orig_idx, ev in indexed:
        u = event_user[orig_idx]
        if u is not None:
            user_events[u].append(ev)
    
    # Remove repeated clicks per user
    # Events already sorted by time for each user
    cleaned_user_events = {}
    for user, evs in user_events.items():
        last_kept_click = {}  # page -> (time, ) of last kept click
        last_kept_click_time = {}  # page -> time
        last_kept_click_global = None  # (page, time) of last kept click overall
        
        kept = []
        last_click_page = None
        last_click_time = None
        
        for ev in evs:
            if ev["type"] == "click":
                page = ev["page"]
                t = ev["time"]
                if last_click_page is not None and last_click_page == page and t - last_click_time <= repeat:
                    # Remove this click
                    pass
                else:
                    kept.append(ev)
                    last_click_page = page
                    last_click_time = t
            else:
                kept.append(ev)
        
        cleaned_user_events[user] = kept
    
    # Form sessions per user
    all_sessions = []
    
    for user, evs in cleaned_user_events.items():
        sessions = []
        current_session = None  # dict with clicks, events, start, end, source, last_event_time
        
        for ev in evs:
            t = ev["time"]
            etype = ev["type"]
            
            if current_session is None:
                if etype == "click":
                    current_session = {
                        "user": user,
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": ev["source"],
                        "last_time": t,
                        "has_leave": False,
                    }
                # ping or leave ignored
            else:
                # Check if session has ended before this event
                ended = False
                if t - current_session["last_time"] >= idle:
                    ended = True
                elif t - current_session["start"] > max_length:
                    ended = True
                elif current_session["has_leave"]:
                    ended = True
                elif etype == "click" and ev["source"] is not None and current_session["source"] is not None and ev["source"] != current_session["source"]:
                    ended = True
                
                if ended:
                    sessions.append(current_session)
                    if etype == "click":
                        current_session = {
                            "user": user,
                            "start": t,
                            "end": t,
                            "clicks": 1,
                            "source": ev["source"],
                            "last_time": t,
                            "has_leave": False,
                        }
                    else:
                        current_session = None
                else:
                    current_session["last_time"] = t
                    if etype == "click":
                        current_session["clicks"] += 1
                        current_session["end"] = t
                        if current_session["source"] is None and ev["source"] is not None:
                            current_session["source"] = ev["source"]
                    elif etype == "leave":
                        current_session["has_leave"] = True
                        current_session["end"] = t
        
        if current_session is not None:
            sessions.append(current_session)
        
        all_sessions.extend(sessions)
    
    # Sort sessions by start, then by user
    all_sessions.sort(key=lambda s: (s["start"], s["user"]))
    
    # Compute average length of sessions with at least 2 clicks
    lengths = [s["end"] - s["start"] for s in all_sessions if s["clicks"] >= 2]
    if lengths:
        # Round half up
        total = sum(lengths)
        n = len(lengths)
        # Round to nearest, half up: (total + n//2) // n? No, use standard rounding
        # half up: floor((2*total + n) / (2*n)) = floor(total/n + 0.5)
        average = (2 * total + n) // (2 * n)
    else:
        average = None
    
    output_sessions = []
    for s in all_sessions:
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
