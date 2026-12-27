def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    # Sort events by time, preserving original order for ties
    indexed = sorted(enumerate(events), key=lambda x: x[1]["time"])
    sorted_events = [e for _, e in indexed]
    
    # Assign users to events
    # Events without user get next user on same device
    # Group by device, find next user for each event
    
    # For each event without user, find the next event on same device with a user
    device_events = {}  # device -> list of (original_index_in_sorted, event)
    for i, e in enumerate(sorted_events):
        d = e["device"]
        if d not in device_events:
            device_events[d] = []
        device_events[d].append((i, e))
    
    assigned_user = {}  # index in sorted_events -> user
    left_out = 0
    
    for d, dev_evts in device_events.items():
        # Find user for each event
        for idx, (si, e) in enumerate(dev_evts):
            if e["user"] is not None:
                assigned_user[si] = e["user"]
            else:
                # Find next event on same device with a user
                found = None
                for j in range(idx + 1, len(dev_evts)):
                    if dev_evts[j][1]["user"] is not None:
                        found = dev_evts[j][1]["user"]
                        break
                if found is not None:
                    assigned_user[si] = found
                else:
                    left_out += 1
                    assigned_user[si] = None
    
    # Group events by user (excluding left out)
    user_events = {}
    for si, e in enumerate(sorted_events):
        u = assigned_user[si]
        if u is None:
            continue
        if u not in user_events:
            user_events[u] = []
        user_events[u].append(e)
    
    # Remove repeated clicks per user
    # Events already sorted by time (preserving original order for ties)
    def remove_repeated_clicks(evts, repeat):
        result = []
        last_click_page = None
        last_click_time = None
        for e in evts:
            if e["type"] == "click":
                if (last_click_page is not None and 
                    e["page"] == last_click_page and 
                    e["time"] - last_click_time <= repeat):
                    # Remove this click
                    continue
                else:
                    last_click_page = e["page"]
                    last_click_time = e["time"]
                    result.append(e)
            else:
                result.append(e)
        return result
    
    all_sessions = []
    
    for user, evts in user_events.items():
        evts = remove_repeated_clicks(evts, repeat)
        
        # Form sessions
        sessions = []
        current = None  # current session dict
        
        for e in evts:
            etype = e["type"]
            etime = e["time"]
            
            if current is not None:
                # Check if session has ended before this event
                ended = False
                last_event_time = current["last_event_time"]
                first_click_time = current["start"]
                
                if etime - last_event_time >= idle:
                    ended = True
                elif etime - first_click_time > max_length:
                    ended = True
                elif current["has_leave"]:
                    ended = True
                elif (etype == "click" and e["source"] is not None and 
                      current["source"] is not None and 
                      e["source"] != current["source"]):
                    ended = True
                
                if ended:
                    sessions.append(current)
                    current = None
            
            if etype == "click":
                if current is None:
                    current = {"user": user, "start": etime, "end": etime,
                               "clicks": 1, "source": e["source"],
                               "last_event_time": etime, "has_leave": False}
                else:
                    current["clicks"] += 1
                    current["end"] = etime
                    current["last_event_time"] = etime
                    if current["source"] is None and e["source"] is not None:
                        current["source"] = e["source"]
            elif etype == "ping":
                if current is not None:
                    current["last_event_time"] = etime
            elif etype == "leave":
                if current is not None:
                    current["has_leave"] = True
                    current["end"] = etime
                    current["last_event_time"] = etime
        
        if current is not None:
            sessions.append(current)
        
        all_sessions.extend(sessions)
    
    # Sort sessions by start, then by user
    all_sessions.sort(key=lambda s: (s["start"], s["user"]))
    
    # Compute average length over sessions with >= 2 clicks
    lengths = [s["end"] - s["start"] for s in all_sessions if s["clicks"] >= 2]
    if lengths:
        # Round half up
        total = sum(lengths)
        n = len(lengths)
        # Round to nearest, half up: (total + n//2) // n? Use: floor((total + n/2) / n)
        # = (2*total + n) // (2*n)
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
            "source": s["source"]
        })
    
    return {
        "sessions": output_sessions,
        "average": average,
        "left_out": left_out
    }
