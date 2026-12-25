import json
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    # Sort events by time, then by original order
    events_with_idx = [(e, i) for i, e in enumerate(events)]
    events_with_idx.sort(key=lambda x: (x[0]["time"], x[1]))
    sorted_events = [e for e, _ in events_with_idx]
    
    # Assign users to events
    device_last_user = {}
    next_user = {}
    for event in reversed(sorted_events):
        if event["user"] is not None:
            device_last_user[event["device"]] = event["user"]
        next_user[id(event)] = device_last_user.get(event["device"])
    
    assigned_events = []
    left_out = 0
    for event in sorted_events:
        if event["user"] is not None:
            assigned_user = event["user"]
        else:
            assigned_user = next_user[id(event)]
        
        if assigned_user is None:
            left_out += 1
        else:
            assigned_events.append((assigned_user, event))
    
    # Group events by user
    user_events = defaultdict(list)
    for user, event in assigned_events:
        user_events[user].append(event)
    
    # Remove repeated clicks
    for user in user_events:
        events_list = user_events[user]
        filtered = []
        last_click_time = {}
        last_click_page = {}
        
        for event in events_list:
            if event["type"] == "click":
                page = event["page"]
                time = event["time"]
                if page in last_click_time and time - last_click_time[page] <= repeat:
                    continue
                last_click_time.clear()
                last_click_time[page] = time
                last_click_page[page] = time
                filtered.append(event)
            else:
                filtered.append(event)
        
        user_events[user] = filtered
    
    # Form sessions
    all_sessions = []
    for user in user_events:
        events_list = user_events[user]
        sessions = []
        current_session = None
        
        for event in events_list:
            if event["type"] == "click":
                # Check if we should end current session
                should_end = False
                
                if current_session is not None:
                    # Check idle timeout
                    time_since_last = event["time"] - current_session["last_event_time"]
                    if time_since_last >= idle:
                        should_end = True
                    
                    # Check max length
                    if event["time"] - current_session["start"] > max_length:
                        should_end = True
                    
                    # Check if session already has a leave
                    if current_session["has_leave"]:
                        should_end = True
                    
                    # Check source conflict
                    if event["source"] is not None and current_session["source"] is not None:
                        if event["source"] != current_session["source"]:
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
                        "last_event_time": event["time"],
                        "has_leave": False
                    }
                else:
                    current_session["end"] = event["time"]
                    current_session["clicks"] += 1
                    current_session["last_event_time"] = event["time"]
                    if event["source"] is not None and current_session["source"] is None:
                        current_session["source"] = event["source"]
            
            elif event["type"] == "ping":
                if current_session is not None and event["time"] - current_session["last_event_time"] < idle and event["time"] - current_session["start"] <= max_length:
                    current_session["last_event_time"] = event["time"]
            
            elif event["type"] == "leave":
                if current_session is not None and event["time"] - current_session["last_event_time"] < idle and event["time"] - current_session["start"] <= max_length:
                    current_session["end"] = event["time"]
                    current_session["has_leave"] = True
                    sessions.append(current_session)
                    current_session = None
        
        if current_session is not None:
            sessions.append(current_session)
        
        all_sessions.extend(sessions)
    
    # Sort sessions
    all_sessions.sort(key=lambda s: (s["start"], s["user"]))
    
    # Calculate average
    multi_click_sessions = [s for s in all_sessions if s["clicks"] >= 2]
    if multi_click_sessions:
        total_length = sum(s["end"] - s["start"] for s in multi_click_sessions)
        average = int(Decimal(total_length) / Decimal(len(multi_click_sessions)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    else:
        average = None
    
    # Format output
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
