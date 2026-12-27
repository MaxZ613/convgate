def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    # Sort events by time, preserving original order for ties
    indexed = sorted(enumerate(events), key=lambda x: x[1]["time"])
    sorted_events = [e for _, e in indexed]
    
    # Step 1: Assign users to events
    # Events without user get the user of the next event on same device that has one
    # Group by device, find next user for each event
    
    # For each event without user, find next event on same device with a user
    device_events = {}  # device -> list of (original_sorted_index, event)
    for i, e in enumerate(sorted_events):
        d = e["device"]
        if d not in device_events:
            device_events[d] = []
        device_events[d].append((i, e))
    
    assigned_user = [None] * len(sorted_events)
    left_out_indices = set()
    
    for i, e in enumerate(sorted_events):
        if e["user"] is not None:
            assigned_user[i] = e["user"]
    
    # For events without user, look forward on same device
    for d, dev_evs in device_events.items():
        # dev_evs is in sorted order
        for j, (i, e) in enumerate(dev_evs):
            if e["user"] is None:
                # Find next event on same device with a user
                found = None
                for k in range(j+1, len(dev_evs)):
                    if dev_evs[k][1]["user"] is not None:
                        found = dev_evs[k][1]["user"]
                        break
                if found is None:
                    left_out_indices.add(i)
                else:
                    assigned_user[i] = found
    
    left_out = len(left_out_indices)
    
    # Step 2: Group events by user
    from collections import defaultdict
    user_events = defaultdict(list)
    for i, e in enumerate(sorted_events):
        if i not in left_out_indices:
            user_events[assigned_user[i]].append(e)
    
    # Step 3: Remove repeated clicks per user
    # Events already sorted by time (and original order for ties)
    def remove_repeated(evs):
        result = []
        last_click_page = None
        last_click_time = None
        for e in evs:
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
    
    # Step 4: Form sessions per user
    all_sessions = []
    
    for user, evs in user_events.items():
        evs = remove_repeated(evs)
        
        sessions = []
        current_session = None  # list of events
        
        for e in evs:
            if current_session is None:
                if e["type"] == "click":
                    current_session = [e]
                # ping/leave ignored if no session open
                continue
            
            # Check if current session has ended before this event
            first_click_time = current_session[0]["time"]
            latest_time = max(ev["time"] for ev in current_session)
            has_leave = any(ev["type"] == "leave" for ev in current_session)
            
            session_ended = (
                has_leave or
                e["time"] - latest_time >= idle or
                e["time"] - first_click_time > max_length
            )
            
            if not session_ended and e["type"] == "click" and e["source"] is not None:
                # Check source conflict
                session_source = next((ev["source"] for ev in current_session 
                                       if ev["type"] == "click" and ev["source"] is not None), None)
                if session_source is not None and session_source != e["source"]:
                    session_ended = True
            
            if session_ended:
                sessions.append(current_session)
                current_session = None
                if e["type"] == "click":
                    current_session = [e]
            else:
                current_session.append(e)
        
        if current_session is not None:
            sessions.append(current_session)
        
        for sess in sessions:
            clicks = [ev for ev in sess if ev["type"] == "click"]
            leaves = [ev for ev in sess if ev["type"] == "leave"]
            start = sess[0]["time"]
            if leaves:
                end = leaves[-1]["time"]
            else:
                end = clicks[-1]["time"] if clicks else start
            source = next((ev["source"] for ev in clicks if ev["source"] is not None), None)
            all_sessions.append({
                "user": user,
                "start": start,
                "end": end,
                "clicks": len(clicks),
                "source": source,
                "_order": len(all_sessions)
            })
    
    # Sort sessions by start, then user, then order
    all_sessions.sort(key=lambda s: (s["start"], s["user"], s["_order"]))
    
    # Compute average
    lengths = [s["end"] - s["start"] for s in all_sessions if s["clicks"] >= 2]
    if lengths:
        total = sum(lengths)
        n = len(lengths)
        # Round half up
        average = (total * 2 + n) // (2 * n)
    else:
        average = None
    
    # Clean output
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
