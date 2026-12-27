def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    # Sort events by time, preserving original order for ties
    sorted_events = sorted(range(len(events)), key=lambda i: events[i]["time"])
    sorted_events = [events[i] for i in sorted_events]
    
    # For each event without a user, assign the user of the next event on same device that has one
    device_events = {}
    for i, e in enumerate(sorted_events):
        d = e["device"]
        if d not in device_events:
            device_events[d] = []
        device_events[d].append(i)
    
    user_assigned = [e["user"] for e in sorted_events]
    
    for d, indices in device_events.items():
        n = len(indices)
        # For each index in indices, if user is None, find next index with a user
        next_user = None
        for j in range(n-1, -1, -1):
            idx = indices[j]
            if sorted_events[idx]["user"] is not None:
                next_user_at = [None] * n
                break
        
        # Simpler: scan backwards
        nu = None
        for j in range(n-1, -1, -1):
            idx = indices[j]
            if sorted_events[idx]["user"] is not None:
                nu = sorted_events[idx]["user"]
            # For events without user, we want NEXT user (after them), not current
            # So we set after processing
        
        # Scan: for position j, next_user[j] = user of first event after j with a user
        next_user = [None] * n
        nu = None
        for j in range(n-1, -1, -1):
            idx = indices[j]
            next_user[j] = nu
            if sorted_events[idx]["user"] is not None:
                nu = sorted_events[idx]["user"]
        
        for j, idx in enumerate(indices):
            if sorted_events[idx]["user"] is None:
                user_assigned[idx] = next_user[j]
    
    # Count left_out and build user event lists
    from collections import defaultdict
    user_events = defaultdict(list)
    left_out = 0
    
    for i, e in enumerate(sorted_events):
        u = user_assigned[i]
        if u is None:
            left_out += 1
        else:
            user_events[u].append(e)
    
    # Remove repeated clicks per user
    for u in user_events:
        evs = user_events[u]
        filtered = []
        last_click_page = None
        last_click_time = None
        for e in evs:
            if e["type"] == "click":
                if (last_click_page is not None and 
                    e["page"] == last_click_page and 
                    e["time"] - last_click_time <= repeat):
                    pass  # Remove this click
                else:
                    last_click_page = e["page"]
                    last_click_time = e["time"]
                    filtered.append(e)
            else:
                filtered.append(e)
        user_events[u] = filtered
    
    # Form sessions per user
    all_sessions = []
    
    for u, evs in user_events.items():
        sessions = []
        current = None
        
        for e in evs:
            t = e["time"]
            etype = e["type"]
            
            if current is not None:
                ended = False
                if t - current["last_event_time"] >= idle:
                    ended = True
                elif t - current["start"] > max_length:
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
                    current = {
                        "start": t, "end": t, "clicks": 1,
                        "source": e["source"], "last_event_time": t, "has_leave": False
                    }
                else:
                    current["clicks"] += 1
                    current["end"] = t
                    current["last_event_time"] = t
                    if current["source"] is None and e["source"] is not None:
                        current["source"] = e["source"]
            elif etype == "ping":
                if current is not None:
                    current["last_event_time"] = t
            elif etype == "leave":
                if current is not None:
                    current["has_leave"] = True
                    current["end"] = t
                    current["last_event_time"] = t
        
        if current is not None:
            sessions.append(current)
        
        for s in sessions:
            all_sessions.append({
                "user": u,
                "start": s["start"],
                "end": s["end"],
                "clicks": s["clicks"],
                "source": s["source"]
            })
    
    # Sort: by start, then by user; same user same start keeps relative order
    all_sessions_indexed = list(enumerate(all_sessions))
    all_sessions_indexed.sort(key=lambda x: (x[1]["start"], x[1]["user"], x[0]))
    all_sessions = [s for _, s in all_sessions_indexed]
    
    # Compute average length for sessions with >= 2 clicks, round half up
    lengths = [s["end"] - s["start"] for s in all_sessions if s["clicks"] >= 2]
    if lengths:
        total = sum(lengths)
        n = len(lengths)
        average = (2 * total + n) // (2 * n)
    else:
        average = None
    
    return {
        "sessions": all_sessions,
        "average": average,
        "left_out": left_out
    }
