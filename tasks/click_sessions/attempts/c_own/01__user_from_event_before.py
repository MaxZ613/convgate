import json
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
    
    # Assign users to events without users
    device_last_user = {}
    for event in sorted_events:
        if event["user"] is not None:
            device_last_user[event["device"]] = event["user"]
        elif event["device"] in device_last_user:
            event["user"] = device_last_user[event["device"]]
    
    # Group events by user
    user_events = defaultdict(list)
    left_out = 0
    for event in sorted_events:
        if event["user"] is not None:
            user_events[event["user"]].append(event)
        else:
            left_out += 1
    
    # Remove repeated clicks
    for user in user_events:
        events_list = user_events[user]
        kept = []
        last_click_page = None
        last_click_time = None
        
        for event in events_list:
            if event["type"] == "click":
                if last_click_page is not None and event["page"] == last_click_page and \
                   event["time"] - last_click_time <= repeat:
                    continue
                kept.append(event)
                last_click_page = event["page"]
                last_click_time = event["time"]
            else:
                kept.append(event)
        
        user_events[user] = kept
    
    # Form sessions
    sessions = []
    for user in user_events:
        events_list = user_events[user]
        current_session = None
        
        for event in events_list:
            if event["type"] == "click":
                # Check if we need to end the current session
                should_end = False
                if current_session is not None:
                    # Check idle timeout
                    if event["time"] - current_session["last_event_time"] >= idle:
                        should_end = True
                    # Check max_length
                    elif event["time"] - current_session["start_time"] > max_length:
                        should_end = True
                    # Check source conflict
                    elif event["source"] is not None and current_session["source"] is not None and \
                         event["source"] != current_session["source"]:
                        should_end = True
                
                if should_end:
                    sessions.append(current_session)
                    current_session = None
                
                # Start new session if needed
                if current_session is None:
                    current_session = {
                        "user": user,
                        "start_time": event["time"],
                        "end_time": event["time"],
                        "last_event_time": event["time"],
                        "clicks": 1,
                        "source": event["source"]
                    }
                else:
                    current_session["end_time"] = event["time"]
                    current_session["last_event_time"] = event["time"]
                    current_session["clicks"] += 1
                    if current_session["source"] is None and event["source"] is not None:
                        current_session["source"] = event["source"]
            
            elif event["type"] == "ping":
                if current_session is not None and event["time"] - current_session["last_event_time"] < idle and event["time"] - current_session["start_time"] <= max_length:
                    current_session["last_event_time"] = event["time"]
            
            elif event["type"] == "leave":
                if current_session is not None and event["time"] - current_session["last_event_time"] < idle and event["time"] - current_session["start_time"] <= max_length:
                    current_session["end_time"] = event["time"]
                    sessions.append(current_session)
                    current_session = None
        
        # Add any remaining open session
        if current_session is not None:
            sessions.append(current_session)
    
    # Sort sessions
    sessions.sort(key=lambda s: (s["start_time"], s["user"]))
    
    # Calculate average length (round half up)
    multi_click_sessions = [s for s in sessions if s["clicks"] >= 2]
    if multi_click_sessions:
        total_length = sum(s["end_time"] - s["start_time"] for s in multi_click_sessions)
        average = int(total_length / len(multi_click_sessions) + 0.5)
    else:
        average = None
    
    # Format output
    output_sessions = [
        {
            "user": s["user"],
            "start": s["start_time"],
            "end": s["end_time"],
            "clicks": s["clicks"],
            "source": s["source"]
        }
        for s in sessions
    ]
    
    return {
        "sessions": output_sessions,
        "average": average,
        "left_out": left_out
    }
