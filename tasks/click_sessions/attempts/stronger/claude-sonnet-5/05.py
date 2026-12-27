import json
from bisect import bisect_right

def solve(data):
    events = data["events"]
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    # Attach original index to preserve order for same-time events
    indexed = list(enumerate(events))

    # Sort by (time, original index) - this is the "order by time" with ties by list order
    indexed.sort(key=lambda x: (x[1]["time"], x[0]))

    # Resolve users: for events without a user, find next event after it on same device with a user
    # Process per device, in the sorted order
    device_events = {}
    for idx, ev in indexed:
        dev = ev["device"]
        device_events.setdefault(dev, []).append((idx, ev))

    # For each device, go through in order, and for events without user, find next with user
    resolved_user = {}  # idx -> user or None (left out)
    for dev, evlist in device_events.items():
        n = len(evlist)
        next_user = None
        # go from end to start
        for i in range(n - 1, -1, -1):
            idx, ev = evlist[i]
            if ev["user"] is not None:
                resolved_user[idx] = ev["user"]
                next_user = ev["user"]
            else:
                resolved_user[idx] = next_user  # may be None -> left out

    left_out = 0
    user_events = {}  # user -> list of (idx, ev) in time order
    for idx, ev in indexed:
        u = resolved_user.get(idx)
        if u is None:
            left_out += 1
            continue
        user_events.setdefault(u, []).append((idx, ev))

    # user_events lists are already in time order since indexed was sorted and we preserve order

    all_sessions = []  # list of dict with user, start, end, clicks, source

    for user, evlist in user_events.items():
        # Remove repeated clicks
        kept_events = []
        last_kept_click = None  # (time, page)
        for idx, ev in evlist:
            if ev["type"] == "click":
                if last_kept_click is not None:
                    last_time, last_page = last_kept_click
                    if ev["page"] == last_page and ev["time"] - last_time <= repeat:
                        # remove this click
                        continue
                kept_events.append((idx, ev))
                last_kept_click = (ev["time"], ev["page"])
            else:
                kept_events.append((idx, ev))

        # Form sessions
        session = None  # dict: start, end, clicks, source, last_event_time, first_click_time, has_leave, ended

        def close_session():
            nonlocal session
            if session is not None:
                all_sessions.append({
                    "user": user,
                    "start": session["start"],
                    "end": session["end"],
                    "clicks": session["clicks"],
                    "source": session["source"],
                })
            session = None

        for idx, ev in kept_events:
            t = ev["time"]
            etype = ev["type"]

            if session is not None:
                # Check if session has ended before this event
                ended = False
                if t - session["last_event_time"] >= idle:
                    ended = True
                if t - session["first_click_time"] > max_length:
                    ended = True
                if session["has_leave"]:
                    ended = True
                # click with different source
                if not ended and etype == "click":
                    src = ev["source"]
                    if src is not None and session["source"] is not None and src != session["source"]:
                        ended = True

                if ended:
                    close_session()

            if session is None:
                if etype == "click":
                    session = {
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": ev["source"],
                        "last_event_time": t,
                        "first_click_time": t,
                        "has_leave": False,
                    }
                else:
                    # ping or leave with no open session: ignored
                    pass
            else:
                # belongs to open session
                if etype == "click":
                    session["clicks"] += 1
                    session["end"] = t
                    session["last_event_time"] = t
                    if session["source"] is None and ev["source"] is not None:
                        session["source"] = ev["source"]
                elif etype == "ping":
                    session["last_event_time"] = t
                    # end not moved
                elif etype == "leave":
                    session["last_event_time"] = t
                    session["end"] = t
                    session["has_leave"] = True

        close_session()

    # Sort sessions
    # by start, then by user (char by char), then order they began (stable)
    # We need to track insertion order per user per start for tie-breaking among same user & same start
    # Use stable sort with key (start, user), since within same user, relative order is preserved by stable sort
    # if original list order (all_sessions) already reflects the order sessions began (since we appended in time order per user,
    # and across users doesn't matter for this tie since user differs)
    
    all_sessions_sorted = sorted(all_sessions, key=lambda s: (s["start"], s["user"]))

    # Compute average
    qualifying = [s for s in all_sessions if s["clicks"] >= 2]
    if qualifying:
        total_length = sum(s["end"] - s["start"] for s in qualifying)
        n = len(qualifying)
        # round to nearest, half rounds up
        # total_length / n, round half up
        from decimal import Decimal, ROUND_HALF_UP
        avg_dec = Decimal(total_length) / Decimal(n)
        avg = int(avg_dec.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    else:
        avg = None

    result = {
        "sessions": [
            {
                "user": s["user"],
                "start": s["start"],
                "end": s["end"],
                "clicks": s["clicks"],
                "source": s["source"],
            }
            for s in all_sessions_sorted
        ],
        "average": avg,
        "left_out": left_out,
    }

    return result
