import json
from collections import defaultdict
from math import floor

def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    # Sort events by time, then by original order
    sorted_events = sorted(enumerate(events), key=lambda x: (x[1]["time"], x[0]))
    sorted_events = [e[1] for e in sorted_events]
    
    # Assign users to events
    events_by_device = defaultdict(list)
    for event in sorted_events:
        events_by_device[event["device"]].append(event)
    
    # Fill in missing users
    for device in events_by_device:
        for i in range(len(events_by_device[device])):
            if events_by_device[device][i]["user"] is None:
                for j in range(i + 1, len(events_by_device[device])):
                    if events_by_device[device][j]["user"] is not None:
                        events_by_device[device][i]["user"] = events_by_device[device][j]["user"]
                        break
    
    # Collect all events by user
    events_by_user = defaultdict(list)
    left_out = 0
    for event in sorted_events:
        if event["user"] is not None:
            events_by_user[event["user"]].append(event)
        else:
            left_out += 1
    
    # Remove repeated clicks
    for user in events_by_user:
        user_events = events_by_user[user]
        filtered = []
        last_click_time = {}
        
        for event in user_events:
            if event["type"] == "click":
                page = event["page"]
                if page in last_click_time and event["time"] - last_click_time[page] <= repeat:
                    continue
                last_click_time.clear()
                last_click_time[page] = event["time"]
            filtered.append(event)
        
        events_by_user[user] = filtered
    
    # Form sessions
    sessions_list = []
    
    for user in events_by_user:
        user_events = events_by_user[user]
        current_session = None
        
        for event in user_events:
            if event["type"] == "click":
                # Check if we need to end the current session
                if current_session is not None:
                    should_end = False
                    
                    # Check idle timeout
                    if event["time"] - current_session["last_event_time"] >= idle:
                        should_end = True
                    
                    # Check max length
                    if event["time"] - current_session["start"] > max_length:
                        should_end = True
                    
                    # Check source mismatch
                    if event["source"] is not None and current_session["source"] is not None:
                        if event["source"] != current_session["source"]:
                            should_end = True
                    
                    if should_end:
                        sessions_list.append(current_session)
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
                    if current_session["source"] is None and event["source"] is not None:
                        current_session["source"] = event["source"]
            
            elif event["type"] == "ping":
                if current_session is not None and event["time"] - current_session["last_event_time"] < idle and event["time"] - current_session["start"] <= max_length:
                    current_session["last_event_time"] = event["time"]
            
            elif event["type"] == "leave":
                if current_session is not None and event["time"] - current_session["last_event_time"] < idle and event["time"] - current_session["start"] <= max_length:
                    current_session["end"] = event["time"]
                    current_session["has_leave"] = True
                    sessions_list.append(current_session)
                    current_session = None
        
        if current_session is not None:
            sessions_list.append(current_session)
    
    # Sort sessions
    sessions_list.sort(key=lambda s: (s["start"], s["user"]))
    
    # Calculate average
    multi_click_sessions = [s for s in sessions_list if s["clicks"] >= 2]
    if multi_click_sessions:
        total_length = sum(s["end"] - s["start"] for s in multi_click_sessions)
        average = round(total_length / len(multi_click_sessions))
    else:
        average = None
    
    # Format output
    output_sessions = [
        {
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"]
        }
        for s in sessions_list
    ]
    
    return {
        "sessions": output_sessions,
        "average": average,
        "left_out": left_out
    }
