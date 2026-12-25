import json
from collections import defaultdict

def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    # Sort events by time, then by original order
    events_with_idx = [(i, e) for i, e in enumerate(events)]
    events_with_idx.sort(key=lambda x: (x[1]["time"], x[0]))
    sorted_events = [e for _, e in events_with_idx]
    
    # Assign users to events
    left_out = 0
    
    for i, event in enumerate(sorted_events):
        if event["user"] is None:
            device = event["device"]
            found_user = False
            for j in range(i + 1, len(sorted_events)):
                if sorted_events[j]["device"] == device and sorted_events[j]["user"] is not None:
                    event["user"] = sorted_events[j]["user"]
                    found_user = True
                    break
            if not found_user:
                event["user"] = None
    
    # Group events by user
    user_events = defaultdict(list)
    for event in sorted_events:
        if event["user"] is not None:
            user_events[event["user"]].append(event)
        else:
            left_out += 1
    
    # Remove repeated clicks
    for user in user_events:
        events_list = user_events[user]
        kept_clicks = []
        last_kept_click = None
        
        for event in events_list:
            if event["type"] == "click":
                if (last_kept_click is None or 
                    event["page"] != last_kept_click["page"] or 
                    event["time"] - last_kept_click["time"] > repeat):
                    kept_clicks.append(event)
                    last_kept_click = event
            else:
                kept_clicks.append(event)
        
        user_events[user] = kept_clicks
    
    # Form sessions
    sessions = []
    
    for user in user_events:
        events_list = user_events[user]
        current_session = None
        
        for event in events_list:
            if event["type"] == "click":
                # Check if we should end current session
                should_end_session = False
                
                if current_session is not None:
                    # Check idle timeout
                    if event["time"] - current_session["last_event_time"] >= idle:
                        should_end_session = True
                    # Check max_length
                    elif event["time"] - current_session["start"] > max_length:
                        should_end_session = True
                    # Check source conflict
                    elif (event["source"] is not None and 
                          current_session["source"] is not None and 
                          event["source"] != current_session["source"]):
                        should_end_session = True
                
                if should_end_session:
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
    
    # Calculate average
    multi_click_sessions = [s for s in sessions if s["clicks"] >= 2]
    if multi_click_sessions:
        total_length = sum(s["end"] - s["start"] for s in multi_click_sessions)
        average = int((total_length + len(multi_click_sessions) // 2) // len(multi_click_sessions))
    else:
        average = None
    
    # Sort sessions
    sessions.sort(key=lambda s: (s["start"], s["user"]))
    
    # Format output
    result = {
        "sessions": [
            {
                "user": s["user"],
                "start": s["start"],
                "end": s["end"],
                "clicks": s["clicks"],
                "source": s["source"]
            }
            for s in sessions
        ],
        "average": average,
        "left_out": left_out
    }
    
    return result
