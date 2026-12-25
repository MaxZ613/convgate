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
    
    # Assign users to events (forward fill on same device)
    user_map = {}
    device_last_user = {}
    for event in sorted_events:
        device = event["device"]
        if event["user"] is not None:
            device_last_user[device] = event["user"]
        if device in device_last_user:
            user_map[id(event)] = device_last_user[device]
    
    # Group events by user
    user_events = defaultdict(list)
    left_out = 0
    for event in sorted_events:
        if id(event) in user_map:
            user_events[user_map[id(event)]].append(event)
        elif event["user"] is not None:
            user_events[event["user"]].append(event)
        else:
            left_out += 1
    
    sessions_list = []
    
    # Process each user
    for user, user_event_list in sorted(user_events.items()):
        # Remove repeated clicks
        kept_clicks = []
        for event in user_event_list:
            if event["type"] == "click":
                # Check if this is a repeat
                is_repeat = False
                if kept_clicks:
                    last_click = None
                    for e in reversed(kept_clicks):
                        if e["type"] == "click":
                            last_click = e
                            break
                    if last_click and last_click["page"] == event["page"] and event["time"] - last_click["time"] <= repeat:
                        is_repeat = True
                
                if not is_repeat:
                    kept_clicks.append(event)
            else:
                kept_clicks.append(event)
        
        # Form sessions
        sessions = []
        current_session = None
        
        for event in kept_clicks:
            if event["type"] == "click":
                # Check if we need to end current session
                should_end = False
                
                if current_session:
                    # Check idle time
                    if event["time"] - current_session["last_event_time"] >= idle:
                        should_end = True
                    # Check max length
                    elif event["time"] - current_session["start"] > max_length:
                        should_end = True
                    # Check if session has leave
                    elif current_session.get("has_leave"):
                        should_end = True
                    # Check source conflict
                    elif event.get("source") and current_session.get("source") and event["source"] != current_session["source"]:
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
                        "source": event.get("source"),
                        "last_event_time": event["time"],
                        "has_leave": False
                    }
                else:
                    current_session["clicks"] += 1
                    current_session["end"] = event["time"]
                    current_session["last_event_time"] = event["time"]
                    if event.get("source") and not current_session["source"]:
                        current_session["source"] = event["source"]
            
            elif event["type"] == "leave":
                if current_session and event["time"] - current_session["last_event_time"] < idle and event["time"] - current_session["start"] <= max_length:
                    current_session["end"] = event["time"]
                    current_session["has_leave"] = True
                    sessions.append(current_session)
                    current_session = None
            
            elif event["type"] == "ping":
                if current_session and event["time"] - current_session["last_event_time"] < idle and event["time"] - current_session["start"] <= max_length:
                    current_session["last_event_time"] = event["time"]
        
        if current_session:
            sessions.append(current_session)
        
        sessions_list.extend(sessions)
    
    # Filter sessions with at least 2 clicks
    multi_click_sessions = [s for s in sessions_list if s["clicks"] >= 2]
    
    # Calculate average
    average = None
    if multi_click_sessions:
        total_length = sum(s["end"] - s["start"] for s in multi_click_sessions)
        avg = Decimal(total_length) / Decimal(len(multi_click_sessions))
        average = int(avg.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    
    # Sort sessions
    sessions_list.sort(key=lambda s: (s["start"], s["user"]))
    
    # Format output
    output_sessions = []
    for s in sessions_list:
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
