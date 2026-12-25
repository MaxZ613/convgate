import json
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    # Sort events by time, then by original order
    events_with_idx = [(e, i) for i, e in enumerate(events)]
    events_with_idx.sort(key=lambda x: (x[0]["time"], x[1]))
    events = [e for e, _ in events_with_idx]
    
    # Assign users to events
    device_to_latest_user = {}
    left_out = 0
    
    for event in events:
        device = event["device"]
        if event["user"] is not None:
            device_to_latest_user[device] = event["user"]
        elif device in device_to_latest_user:
            event["user"] = device_to_latest_user[device]
        else:
            event["user"] = None
    
    # Group events by user
    user_events = defaultdict(list)
    for event in events:
        if event["user"] is not None:
            user_events[event["user"]].append(event)
        else:
            left_out += 1
    
    # Remove repeated clicks
    for user in user_events:
        user_evts = user_events[user]
        filtered = []
        last_click_time = {}  # page -> time
        
        for event in user_evts:
            if event["type"] == "click":
                page = event["page"]
                if page in last_click_time and event["time"] - last_click_time[page] <= repeat:
                    # Remove this click
                    continue
                last_click_time.clear()
                last_click_time[page] = event["time"]
            filtered.append(event)
        
        user_events[user] = filtered
    
    # Form sessions
    sessions = []
    
    for user in user_events:
        user_evts = user_events[user]
        current_session = None
        
        for event in user_evts:
            event_type = event["type"]
            event_time = event["time"]
            
            if event_type == "click":
                # Check if we need to end current session
                should_end = False
                
                if current_session is not None:
                    # Check idle
                    if event_time - current_session["last_event_time"] >= idle:
                        should_end = True
                    # Check max_length
                    elif event_time - current_session["start_time"] > max_length:
                        should_end = True
                    # Check if session has leave
                    elif current_session["has_leave"]:
                        should_end = True
                    # Check source conflict
                    elif event["source"] is not None:
                        session_source = current_session["source"]
                        if session_source is not None and session_source != event["source"]:
                            should_end = True
                
                if should_end:
                    sessions.append(current_session)
                    current_session = None
                
                # Start new session if no open session
                if current_session is None:
                    current_session = {
                        "user": user,
                        "start_time": event_time,
                        "end_time": event_time,
                        "last_event_time": event_time,
                        "clicks": 1,
                        "source": event["source"],
                        "has_leave": False
                    }
                else:
                    current_session["end_time"] = event_time
                    current_session["last_event_time"] = event_time
                    current_session["clicks"] += 1
                    if event["source"] is not None and current_session["source"] is None:
                        current_session["source"] = event["source"]
            
            elif event_type == "ping":
                if current_session is not None and event_time - current_session["last_event_time"] < idle and event_time - current_session["start_time"] <= max_length:
                    current_session["last_event_time"] = event_time
            
            elif event_type == "leave":
                if current_session is not None and event_time - current_session["last_event_time"] < idle and event_time - current_session["start_time"] <= max_length:
                    current_session["end_time"] = event_time
                    current_session["has_leave"] = True
                    sessions.append(current_session)
                    current_session = None
        
        # Close any remaining session
        if current_session is not None:
            sessions.append(current_session)
    
    # Format sessions for output
    output_sessions = []
    for session in sessions:
        output_sessions.append({
            "user": session["user"],
            "start": session["start_time"],
            "end": session["end_time"],
            "clicks": session["clicks"],
            "source": session["source"]
        })
    
    # Sort sessions
    output_sessions.sort(key=lambda s: (s["start"], s["user"], sessions.index(next(sess for sess in sessions if sess["user"] == s["user"] and sess["start_time"] == s["start"]))))
    
    # Recalculate sorted order properly
    output_sessions = []
    for session in sessions:
        output_sessions.append({
            "user": session["user"],
            "start": session["start_time"],
            "end": session["end_time"],
            "clicks": session["clicks"],
            "source": session["source"]
        })
    
    output_sessions.sort(key=lambda s: (s["start"], s["user"]))
    
    # Calculate average
    multi_click_sessions = [s for s in output_sessions if s["clicks"] >= 2]
    average = None
    if multi_click_sessions:
        total_length = sum(s["end"] - s["start"] for s in multi_click_sessions)
        avg = Decimal(total_length) / Decimal(len(multi_click_sessions))
        average = int(avg.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    
    return {
        "sessions": output_sessions,
        "average": average,
        "left_out": left_out
    }
