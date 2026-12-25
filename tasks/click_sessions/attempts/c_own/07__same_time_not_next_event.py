import json
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    # Sort events by time, then by original order
    indexed_events = [(i, e) for i, e in enumerate(events)]
    indexed_events.sort(key=lambda x: (x[1]["time"], x[0]))
    
    # Step 1: Assign users to events
    assigned_events = []
    left_out = 0
    for idx, event in indexed_events:
        if event["user"] is not None:
            assigned_events.append((idx, event, event["user"]))
        else:
            # Find next event on same device with a user
            device = event["device"]
            user = None
            for idx2, event2 in indexed_events:
                if event2["device"] == device and event2["time"] > event["time"] and event2["user"] is not None:
                    user = event2["user"]
                    break
            if user is not None:
                assigned_events.append((idx, event, user))
            else:
                left_out += 1
    
    # Step 2: Group events by user and sort by time
    user_events = defaultdict(list)
    for idx, event, user in assigned_events:
        user_events[user].append((event["time"], idx, event))
    
    # Step 3: Remove repeated clicks
    for user in user_events:
        events_list = user_events[user]
        kept = []
        last_kept_click = None
        
        for time, idx, event in events_list:
            if event["type"] == "click":
                if last_kept_click is None or event["page"] != last_kept_click[2]["page"] or time - last_kept_click[0] > repeat:
                    kept.append((time, idx, event))
                    last_kept_click = (time, idx, event)
            else:
                kept.append((time, idx, event))
        
        user_events[user] = kept
    
    # Step 4: Form sessions
    sessions = []
    for user in sorted(user_events.keys()):
        events_list = user_events[user]
        current_session = None
        
        for time, idx, event in events_list:
            if event["type"] == "click":
                # Check if we should end current session
                should_end = False
                if current_session is not None:
                    # Check idle
                    if time - current_session["last_event_time"] >= idle:
                        should_end = True
                    # Check max_length
                    elif time - current_session["start"] > max_length:
                        should_end = True
                    # Check leave
                    elif current_session["has_leave"]:
                        should_end = True
                    # Check source conflict
                    elif event["source"] is not None and current_session["source"] is not None and event["source"] != current_session["source"]:
                        should_end = True
                
                if should_end:
                    sessions.append(current_session)
                    current_session = None
                
                # Start new session if no open session
                if current_session is None:
                    current_session = {
                        "user": user,
                        "start": time,
                        "end": time,
                        "clicks": 1,
                        "source": event["source"],
                        "last_event_time": time,
                        "has_leave": False
                    }
                else:
                    current_session["end"] = time
                    current_session["clicks"] += 1
                    current_session["last_event_time"] = time
                    if current_session["source"] is None and event["source"] is not None:
                        current_session["source"] = event["source"]
            elif event["type"] == "ping":
                if current_session is not None and time - current_session["last_event_time"] < idle and time - current_session["start"] <= max_length and not current_session["has_leave"]:
                    current_session["last_event_time"] = time
            elif event["type"] == "leave":
                if current_session is not None and time - current_session["last_event_time"] < idle and time - current_session["start"] <= max_length and not current_session["has_leave"]:
                    current_session["end"] = time
                    current_session["has_leave"] = True
        
        if current_session is not None:
            sessions.append(current_session)
    
    # Step 5: Filter sessions with at least 2 clicks and calculate average
    multi_click_sessions = [s for s in sessions if s["clicks"] >= 2]
    
    if multi_click_sessions:
        total_length = sum(s["end"] - s["start"] for s in multi_click_sessions)
        average = int((Decimal(total_length) / Decimal(len(multi_click_sessions))).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    else:
        average = None
    
    # Step 6: Sort sessions
    sessions.sort(key=lambda s: (s["start"], s["user"]))
    
    # Step 7: Format output
    result_sessions = []
    for s in sessions:
        result_sessions.append({
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"]
        })
    
    return {
        "sessions": result_sessions,
        "average": average,
        "left_out": left_out
    }
