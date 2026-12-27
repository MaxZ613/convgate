from collections import defaultdict


def solve(data):
    events = data.get("events", []) or []
    idle = data["idle"]
    max_length = data["max_length"]
    repeat = data["repeat"]

    # Index original positions for stable ordering by time.
    indexed = list(enumerate(events))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))

    # Assign users to events: events without user take the next user-bearing
    # event on the same device (in time order).
    assigned = [None] * len(indexed)
    # Process in reverse per device to find next user.
    next_user_by_device = {}
    for pos in range(len(indexed) - 1, -1, -1):
        _, ev = indexed[pos]
        dev = ev["device"]
        if ev.get("user") is not None:
            next_user_by_device[dev] = ev["user"]
            assigned[pos] = ev["user"]
        else:
            assigned[pos] = next_user_by_device.get(dev)

    left_out = sum(1 for u in assigned if u is None)

    per_user = defaultdict(list)
    for pos, (_, ev) in enumerate(indexed):
        u = assigned[pos]
        if u is None:
            continue
        per_user[u].append(ev)

    sessions = []  # dicts with user, start, end, clicks, source, order index
    order_counter = 0

    for user, evs in per_user.items():
        # Remove repeated clicks.
        kept = []  # list of events kept (in order), with click flag
        last_kept_click = None  # (page, time)
        removed_ids = set()
        for idx, ev in enumerate(evs):
            if ev["type"] == "click":
                if last_kept_click is not None:
                    lp, lt = last_kept_click
                    if lp == ev["page"] and ev["time"] - lt <= repeat:
                        removed_ids.add(idx)
                        continue
                last_kept_click = (ev["page"], ev["time"])
        remaining = [ev for idx, ev in enumerate(evs) if idx not in removed_ids]

        # Form sessions.
        cur = None  # dict with start, last_time, first_click_time, end, clicks, source, ended
        user_sessions = []
        for ev in remaining:
            t = ev["time"]
            typ = ev["type"]
            if cur is not None:
                ended = False
                if t - cur["last_time"] >= idle:
                    ended = True
                elif t - cur["first_click"] > max_length:
                    ended = True
                elif cur["left"]:
                    ended = True
                elif typ == "click" and ev.get("source") is not None \
                        and cur["source"] is not None and ev["source"] != cur["source"]:
                    ended = True
                if ended:
                    user_sessions.append(cur)
                    cur = None
            if cur is None:
                if typ == "click":
                    cur = {
                        "user": user,
                        "start": t,
                        "end": t,
                        "clicks": 1,
                        "source": ev.get("source"),
                        "last_time": t,
                        "first_click": t,
                        "left": False,
                        "order": order_counter,
                    }
                    order_counter += 1
                # ping/leave without open session: ignored
                continue
            # Open session accepts the event.
            cur["last_time"] = t
            if typ == "click":
                cur["end"] = t
                cur["clicks"] += 1
                if cur["source"] is None and ev.get("source") is not None:
                    cur["source"] = ev["source"]
            elif typ == "leave":
                cur["end"] = t
                cur["left"] = True
        if cur is not None:
            user_sessions.append(cur)
        sessions.extend(user_sessions)

    sessions.sort(key=lambda s: (s["start"], s["user"], s["order"]))

    out_sessions = []
    lengths = []
    for s in sessions:
        out_sessions.append({
            "user": s["user"],
            "start": s["start"],
            "end": s["end"],
            "clicks": s["clicks"],
            "source": s["source"],
        })
        if s["clicks"] >= 2:
            lengths.append(s["end"] - s["start"])

    if lengths:
        total = sum(lengths)
        n = len(lengths)
        average = (2 * total + n) // (2 * n)
    else:
        average = None

    return {"sessions": out_sessions, "average": average, "left_out": left_out}
