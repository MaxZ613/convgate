from collections import defaultdict

def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    # Sort events by time, maintaining order for same time
    events = sorted(events, key=lambda e: e["time"])
    
    # Assign users to events without users
    user_map = {}  # event_index -> user
    
    for i, event in enumerate(events):
        if event["user"] is not None:
            user_map[i] = event["user"]
        else:
            # Find next event on same device with a user
            found_user = None
            for j in range(i + 1, len(events)):
                if events[j]["device"] == event["device"] and events[j]["user"] is not None:
                    found_user = events[j]["user"]
                    break
            if found_user is not None:
                user_map[i] = found_user
    
    left_out = sum(1 for i in range(len(events)) if i not in user_map)
    
    # Group events by user
    user_events = defaultdict(list)
    for i, event in enumerate(events):
        if i in user_map:
            user_events[user_map[i]].append(event)
    
    # Remove repeated clicks
    for user in user_events:
        events_list = user_events[user]
        filtered = []
        last_click_time = {}  # page -> time
        
        for event in events_list:
            if event["type"] == "click":
                page = event["page"]
                if page in last_click_time and event["time"] - last_click_time[page] <= repeat:
                    continue
                last_click_time.clear()
                last_click_time[page] = event["time"]
            filtered.append(event)
        
        user_events[user] = filtered
    
    # Form sessions
    sessions = []
    
    for user in user_events:
        events_list = user_events[user]
        current_session = None
        
        for event in events_list:
            if event["type"] == "click":
                # Check if we need to end current session
                should_end = False
                
                if current_session is not None:
                    # Check idle
                    if event["time"] - current_session["last_event_time"] >= idle:
                        should_end = True
                    # Check max_length
                    elif event["time"] - current_session["start"] > max_length:
                        should_end = True
                    # Check source conflict
                    elif event["source"] is not None and current_session["source"] is not None and event["source"] != current_session["source"]:
                        should_end = True
                
                if should_end:
                    sessions.append(current_session)
                    current_session = None
                
                # Start new session if needed
                if current_session is None:
                    current_session = {
                        "user": user,
                        "start": event["time"],
                        "end": event["time"],
                        "clicks": 1,
                        "source": event["source"],
                        "last_event_time": event["time"]
                    }
                else:
                    current_session["end"] = event["time"]
                    current_session["clicks"] += 1
                    current_session["last_event_time"] = event["time"]
                    if current_session["source"] is None and event["source"] is not None:
                        current_session["source"] = event["source"]
            
            elif event["type"] == "ping":
                if current_session is not None and event["time"] - current_session["last_event_time"] < idle and event["time"] - current_session["start"] <= max_length:
                    current_session["last_event_time"] = event["time"]
            
            elif event["type"] == "leave":
                if current_session is not None and event["time"] - current_session["last_event_time"] < idle and event["time"] - current_session["start"] <= max_length:
                    current_session["end"] = event["time"]
                    sessions.append(current_session)
                    current_session = None
        
        # Close any remaining session
        if current_session is not None:
            sessions.append(current_session)
    
    # Sort sessions
    sessions.sort(key=lambda s: (s["start"], s["user"]))
    
    # Calculate average
    multi_click_sessions = [s for s in sessions if s["clicks"] >= 2]
    if multi_click_sessions:
        total_length = sum(s["end"] - s["start"] for s in multi_click_sessions)
        average = round(total_length / len(multi_click_sessions))
    else:
        average = None
    
    # Format output
    output_sessions = []
    for s in sessions:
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
