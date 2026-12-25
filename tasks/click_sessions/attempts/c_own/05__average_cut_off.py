import json
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]
    
    # Sort events by time, then by original order
    sorted_events = sorted(enumerate(events), key=lambda x: (x[1]["time"], x[0]))
    sorted_events = [e[1] for e in sorted_events]
    
    # Step 1: Assign users to events without users
    device_last_user = {}
    for event in sorted_events:
        if event["user"] is not None:
            device_last_user[event["device"]] = event["user"]
    
    # Reverse pass to assign users
    user_assignment = {}
    current_user = {}
    for i in range(len(sorted_events) - 1, -1, -1):
        event = sorted_events[i]
        if event["user"] is not None:
            current_user[event["device"]] = event["user"]
        if event["device"] in current_user:
            user_assignment[i] = current_user[event["device"]]
    
    # Step 2: Remove repeated clicks
    user_events = defaultdict(list)
    left_out = 0
    
    for i, event in enumerate(sorted_events):
        if i in user_assignment:
            user = user_assignment[i]
            user_events[user].append((i, event))
        elif event["user"] is not None:
            user_events[event["user"]].append((i, event))
        else:
            left_out += 1
    
    kept_clicks = set()
    for user in user_events:
        last_click_time = None
        last_click_page = None
        for idx, event in user_events[user]:
            if event["type"] == "click":
                if last_click_time is None or last_click_page != event["page"] or event["time"] - last_click_time > repeat:
                    kept_clicks.add(idx)
                    last_click_time = event["time"]
                    last_click_page = event["page"]
    
    # Step 3: Form sessions
    sessions_list = []
    
    for user in sorted(user_events.keys()):
        events_for_user = user_events[user]
        current_session = None
        
        for idx, event in events_for_user:
            if event["type"] == "click" and idx not in kept_clicks:
                continue
            
            if event["type"] == "click":
                # Check if we need to end current session
                should_end = False
                if current_session is not None:
                    # Check idle
                    if event["time"] - current_session["last_event_time"] >= idle:
                        should_end = True
                    # Check max_length
                    elif event["time"] - current_session["start_time"] > max_length:
                        should_end = True
                    # Check source conflict
                    elif event["source"] is not None and current_session["source"] is not None and event["source"] != current_session["source"]:
                        should_end = True
                
                if should_end:
                    sessions_list.append(current_session)
                    current_session = None
                
                # Start new session if no open session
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
                    if current_session["source"] is None:
                        current_session["source"] = event["source"]
            
            elif event["type"] == "ping":
                if current_session is not None and event["time"] - current_session["last_event_time"] < idle and event["time"] - current_session["start_time"] <= max_length:
                    current_session["last_event_time"] = event["time"]
            
            elif event["type"] == "leave":
                if current_session is not None and event["time"] - current_session["last_event_time"] < idle and event["time"] - current_session["start_time"] <= max_length:
                    current_session["end_time"] = event["time"]
                    sessions_list.append(current_session)
                    current_session = None
        
        if current_session is not None:
            sessions_list.append(current_session)
    
    # Step 4: Sort sessions
    sessions_list.sort(key=lambda s: (s["start_time"], s["user"]))
    
    # Step 5: Calculate average length
    multi_click_sessions = [s for s in sessions_list if s["clicks"] >= 2]
    if multi_click_sessions:
        total_length = sum(s["end_time"] - s["start_time"] for s in multi_click_sessions)
        average = int(Decimal(total_length) / Decimal(len(multi_click_sessions)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    else:
        average = None
    
    # Step 6: Format output
    output_sessions = [
        {
            "user": s["user"],
            "start": s["start_time"],
            "end": s["end_time"],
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
