import json
from datetime import date, datetime, timedelta

def parse_date(s):
    return date.fromisoformat(s)

def parse_time(s):
    h, m = s.split(':')
    return int(h)*60+int(m)

def fmt_time(m):
    return f"{m//60:02d}:{m%60:02d}"

def solve(data):
    from_d = parse_date(data["from"])
    to_d = parse_date(data["to"])
    closed = set(parse_date(d) for d in data["closed"])
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    series_list = data["series"]

    all_bookings = []  # each: dict with info

    for s_idx, s in enumerate(series_list):
        sid = s["id"]
        room = s["room"]
        priority = s["priority"]
        first = parse_date(s["first"])
        repeat = s["repeat"]
        every = s["every"]
        weekdays = s.get("weekdays", [])
        times = s.get("times")
        stop = s.get("stop")
        stop_d = parse_date(stop) if stop else None
        start_min = parse_time(s["start"])
        minutes = s["minutes"]
        skip = set(parse_date(d) for d in s.get("skip", []))
        moves = {}
        for mv in s.get("moves", []):
            moves[parse_date(mv["date"])] = (parse_date(mv["to_date"]), parse_time(mv["to_start"]))

        # generate dates of series
        dates = []
        if repeat == "weekly":
            # find Monday of week containing first
            first_monday = first - timedelta(days=(first.isoweekday()-1))
            wd_set = set(weekdays)
            week_idx = 0
            count = 0
            # we need to iterate weeks until we have enough or exceed stop
            # determine upper bound: stop_d or some max based on times
            # We'll iterate week by week
            max_days_span = 1000  # per spec, dates at most 1000 days apart, but times up to 200
            # compute a safe upper bound date
            if stop_d:
                upper = stop_d
            else:
                upper = None
            
            while True:
                week_start = first_monday + timedelta(weeks=week_idx*every)
                # check termination conditions early
                if upper is not None and week_start > upper + timedelta(days=400):
                    break
                if times is not None and count >= times:
                    break
                days_this_week = []
                for wd in sorted(wd_set):
                    d = week_start + timedelta(days=wd-1)
                    if d < first:
                        continue
                    if upper is not None and d >= upper:
                        continue
                    days_this_week.append(d)
                days_this_week.sort()
                for d in days_this_week:
                    if times is not None and count >= times:
                        break
                    dates.append(d)
                    count += 1
                week_idx += 1
                if times is not None and count >= times:
                    break
                # safety: if no weekdays match ever (shouldn't happen) avoid infinite loop
                if week_idx > 20000:
                    break
                if upper is None and times is None:
                    break  # shouldn't happen per spec but safety
        else:  # monthly
            count = 0
            month_idx = 0
            day_of_month = first.day
            base_year = first.year
            base_month = first.month
            if stop_d:
                upper = stop_d
            else:
                upper = None
            while True:
                if times is not None and count >= times:
                    break
                total_month = base_month - 1 + month_idx*every
                y = base_year + total_month // 12
                m = total_month % 12 + 1
                # check if day_of_month valid in this month
                try:
                    d = date(y, m, day_of_month)
                    valid = True
                except ValueError:
                    valid = False
                    d = None
                if valid:
                    if d < first:
                        month_idx += 1
                        continue
                    if upper is not None and d >= upper:
                        break
                    dates.append(d)
                    count += 1
                month_idx += 1
                if month_idx > 20000:
                    break
                if upper is None and times is None:
                    break

        # Now process each date: skip, move
        for d in dates:
            is_skipped = d in skip
            if d in moves:
                to_date, to_start = moves[d]
                moved = True
                b_date = to_date
                b_start = to_start
            else:
                moved = False
                b_date = d
                b_start = start_min
            if is_skipped:
                continue
            all_bookings.append({
                "series_id": sid,
                "series_idx": s_idx,
                "orig_date": d,
                "room": room,
                "priority": priority,
                "moved": moved,
                "date": b_date,
                "start": b_start,
                "minutes": minutes,
            })

    # Filter by closed and period
    filtered = []
    for b in all_bookings:
        if b["date"] < from_d or b["date"] > to_d:
            continue
        if b["date"] in closed:
            continue
        filtered.append(b)

    # Sort for granting order
    def grant_key(b):
        return (-b["priority"], 1 if b["moved"] else 0, b["series_idx"], b["orig_date"])

    ordered = sorted(filtered, key=grant_key)

    # For each room, track granted bookings with their end time and series id
    # end time computed as start + minutes (in absolute minutes from some epoch using date+minutes)
    granted_by_room = {r: [] for r in rooms}

    def to_abs_minutes(d, start_min):
        # convert date to minutes using ordinal
        return d.toordinal()*1440 + start_min

    results = []
    for b in ordered:
        room = b["room"]
        gap = rooms[room]
        abs_start = to_abs_minutes(b["date"], b["start"])
        abs_end = abs_start + b["minutes"]
        blocked_by = None
        clash_candidates = []
        for g in granted_by_room[room]:
            g_start = g["abs_start"]
            g_end = g["abs_end"]
            # clash if overlap or gap violated
            # no gap needed check: if intervals [abs_start,abs_end) and [g_start,g_end) 
            # clash if not (abs_end + gap <= g_start or g_end + gap <= abs_start)
            if not (abs_end + gap <= g_start or g_end + gap <= abs_start):
                clash_candidates.append(g)
        granted = len(clash_candidates) == 0
        if not granted:
            # pick the one that starts earliest
            earliest = min(clash_candidates, key=lambda x: x["abs_start"])
            blocked_by = earliest["series_id"]
        if granted:
            granted_by_room[room].append({
                "abs_start": abs_start,
                "abs_end": abs_end,
                "series_id": b["series_id"],
            })
        results.append({
            "date": b["date"].isoformat(),
            "start": fmt_time(b["start"]),
            "room": room,
            "series": b["series_id"],
            "granted": granted,
            "blocked_by": blocked_by,
            "_sort_date": b["date"],
            "_sort_start": b["start"],
            "_sort_room": room,
        })

    # preserve order of consideration as tiebreak - use stable sort
    final_sorted = sorted(enumerate(results), key=lambda x: (x[1]["_sort_date"], x[1]["_sort_start"], x[1]["_sort_room"], x[0]))

    output = []
    for idx, r in final_sorted:
        output.append({
            "date": r["date"],
            "start": r["start"],
            "room": r["room"],
            "series": r["series"],
            "granted": r["granted"],
            "blocked_by": r["blocked_by"],
        })

    return output
