def solve(data):
    from collections import defaultdict
    
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    # Sort events by time, preserving original order for ties
    indexed = list(enumerate(events))
    indexed.sort(key=lambda x: (x[1]["time"], x[0]))
    sorted_events = [e for _, e in indexed]
    
    # Assign users to events (null user gets next user on same device)
    assigned_user = [e["user"] for e in sorted_events]
    
    device_indices = defaultdict(list)
    for i, e in enumerate(sorted_events):
        device_indices[e["device"]].append(i)
    
    for device, indices in device_indices.items():
        for pos, i in enumerate(indices):
            if assigned_user[i] is None:
                found = None
                for j in range(pos + 1, len(indices)):
                    idx = indices[j]
                    if sorted_events[idx]["user"] is not None:
                        found = sorted_events[idx]["user"]
                        break
                assigned_user[i] = found
    
    left_out = sum(1 for u in assigned_user if u is None)
    
    # Group events by user (maintaining sorted order)
    user_events = defaultdict(list)
    for i, e in enumerate(sorted_events):
        u = assigned_user[i]
        if u is not None:
            user_events[u].append(e)
    
    def remove_repeated(evts, repeat_time):
        result = []
        last_click_page = None
        last_click_time = None
        for e in evts:
            if e["type"] == "click":
                if (last_click_page is not None and
                        e["page"] == last_click_page and
                        e["time"] - last_click_time <= repeat_time):
                    pass  # removed
                else:
                    last_click_page = e["page"]
                    last_click_time = e["time"]
                    result.append(e)
            else:
                result.append(e)
        return result
    
    all_sessions = []
    
    for user in user_events:
        evts = remove_repeated(user_events[user], repeat)
        
        cur = None
        
        for e in evts:
            etype = e["type"]
            etime = e["time"]
            
            if cur is not None:
                ended = False
                if etime - cur["last_event_time"] >= idle:
                    ended = True
                elif etime - cur["start"] > max_length:
                    ended = True
                elif cur["has_leave"]:
                    ended = True
                elif (etype == "click" and
                      e["source"] is not None and
                      cur["source"] is not None and
                      e["source"] != cur["source"]):
                    ended = True
                
                if ended:
                    all_sessions.append({
                        "user": user,
                        "start": cur["start"],
                        "end": cur["end"],
                        "clicks": cur["clicks"],
                        "source": cur["source"]
                    })
                    cur = None
            
            if etype == "click":
                if cur is None:
                    cur = {
                        "start": etime,
                        "end": etime,
                        "clicks": 1,
                        "source": e["source"],
                        "last_event_time": etime,
                        "has_leave": False
                    }
                else:
                    cur["clicks"] += 1
                    cur["end"] = etime
                    cur["last_event_time"] = etime
                    if cur["source"] is None:
                        cur["source"] = e["source"]
            elif etype == "ping":
                if cur is not None:
                    cur["last_event_time"] = etime
            elif etype == "leave":
                if cur is not None:
                    cur["has_leave"] = True
                    cur["end"] = etime
                    cur["last_event_time"] = etime
        
        if cur is not None:
            all_sessions.append({
                "user": user,
                "start": cur["start"],
                "end": cur["end"],
                "clicks": cur["clicks"],
                "source": cur["source"]
            })
    
    # Sort by start, then by user; stable sort preserves same-user same-start order
    all_sessions.sort(key=lambda s: (s["start"], s["user"]))
    
    # Average length of sessions with >= 2 clicks, rounded half-up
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
