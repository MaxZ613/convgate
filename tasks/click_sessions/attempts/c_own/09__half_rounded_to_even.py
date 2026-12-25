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
    
    # Step 1: Assign users to events
    event_users = []
    
    for event in sorted_events:
        device = event["device"]
        user = event["user"]
        
        if user is not None:
            event_users.append(user)
        else:
            # Find next event on same device with a user
            found_user = None
            for future_event in sorted_events[sorted_events.index(event)+1:]:
                if future_event["device"] == device and future_event["user"] is not None:
                    found_user = future_event["user"]
                    break
            event_users.append(found_user)
    
    # Count left_out events
    left_out = sum(1 for user in event_users if user is None)
    
    # Step 2: Filter events with valid users and group by user
    user_events = defaultdict(list)
    for event, user in zip(sorted_events, event_users):
        if user is not None:
            user_events[user].append(event)
    
    # Step 3: Remove repeated clicks
    for user in user_events:
        events_list = user_events[user]
        kept_clicks = []
        
        for event in events_list:
            if event["type"] == "click":
                # Check if this is a repeat of the last kept click
                is_repeat = False
                if kept_clicks:
                    last_click = None
                    for e in reversed(kept_clicks):
                        if e["type"] == "click":
                            last_click = e
                            break
                    
                    if last_click and last_click["page"] == event["page"] and \
                       event["time"] - last_click["time"] <= repeat:
                        is_repeat = True
                
                if not is_repeat:
                    kept_clicks.append(event)
            else:
                kept_clicks.append(event)
        
        user_events[user] = kept_clicks
    
    # Step 4: Form sessions
    sessions = []
    
    for user in sorted(user_events.keys()):
        events_list = user_events[user]
        current_session = None
        
        for event in events_list:
            event_type = event["type"]
            event_time = event["time"]
            
            # Check if current session should end
            should_end = False
            
            if current_session is not None:
                # Check idle timeout
                if event_time - current_session["last_event_time"] >= idle:
                    should_end = True
                
                # Check max_length
                if event_time - current_session["start"] > max_length:
                    should_end = True
                
                # Check if session contains a leave
                if current_session["has_leave"]:
                    should_end = True
                
                # Check source conflict for clicks
                if event_type == "click" and event.get("source") is not None:
                    if current_session["source"] is not None and \
                       current_session["source"] != event["source"]:
                        should_end = True
            
            # Handle the event
            if event_type == "click":
                if should_end or current_session is None:
                    # Start new session
                    if current_session is not None:
                        sessions.append(current_session)
                    
                    current_session = {
                        "user": user,
                        "start": event_time,
                        "end": event_time,
                        "clicks": 1,
                        "source": event.get("source"),
                        "last_event_time": event_time,
                        "has_leave": False
                    }
                else:
                    # Add to current session
                    current_session["end"] = event_time
                    current_session["clicks"] += 1
                    current_session["last_event_time"] = event_time
                    if current_session["source"] is None:
                        current_session["source"] = event.get("source")
            
            elif event_type == "ping":
                if current_session is not None and not should_end:
                    current_session["last_event_time"] = event_time
            
            elif event_type == "leave":
                if current_session is not None and not should_end:
                    current_session["end"] = event_time
                    current_session["last_event_time"] = event_time
                    current_session["has_leave"] = True
        
        if current_session is not None:
            sessions.append(current_session)
    
    # Step 5: Calculate average length
    multi_click_sessions = [s for s in sessions if s["clicks"] >= 2]
    
    if multi_click_sessions:
        total_length = sum(s["end"] - s["start"] for s in multi_click_sessions)
        average = round(total_length / len(multi_click_sessions))
    else:
        average = None
    
    # Step 6: Sort sessions
    sessions.sort(key=lambda s: (s["start"], s["user"]))
    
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
