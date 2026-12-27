from datetime import date, timedelta, datetime

def parse_date(s):
    return datetime.strptime(s, "%Y-%m-%d").date()

def parse_time(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)

def fmt_date(d):
    return d.strftime("%Y-%m-%d")

def fmt_time(mins):
    return f"{mins // 60:02d}:{mins % 60:02d}"

def monday_of_week(d):
    return d - timedelta(days=d.weekday())

def add_months(d, n):
    # add n months to date d, same day-of-month if possible, else invalid
    total_month = (d.month - 1) + n
    year = d.year + total_month // 12
    month = total_month % 12 + 1
    day = d.day
    # check validity
    import calendar
    last_day = calendar.monthrange(year, month)[1]
    if day > last_day:
        return None
    return date(year, month, day)

def gen_series_dates(s):
    first = parse_date(s["first"])
    stop = parse_date(s["stop"]) if s.get("stop") else None
    times = s.get("times")
    repeat = s["repeat"]
    every = s["every"]
    dates = []
    
    if repeat == "weekly":
        weekdays = s["weekdays"]  # 1=Mon..7=Sun
        base_week = monday_of_week(first)
        week_idx = 0
        # generate weeks until we have enough or exceed stop
        # need upper bound; use times (max 200) or stop constraint
        max_weeks = 2000  # safety, every up to 12, times up to 200 -> 200*12=2400 weeks needed worst case
        if times is not None:
            max_weeks = times * every + every + 10
        else:
            max_weeks = 100000  # will be bounded by stop check below in loop
        
        count = 0
        w = 0
        while True:
            if times is not None and count >= times:
                break
            week_start = base_week + timedelta(weeks=w*every)
            # check if this week could still produce dates before continuing indefinitely when stop is set
            candidates = []
            for wd in sorted(weekdays):
                d = week_start + timedelta(days=wd-1)
                if d >= first:
                    candidates.append(d)
            candidates.sort()
            if stop is not None and week_start > stop:
                # all future weeks are after stop too since weeks increase
                break
            for d in candidates:
                if stop is not None and d >= stop:
                    continue
                if times is not None and count >= times:
                    break
                dates.append(d)
                count += 1
            w += 1
            if stop is None and times is None:
                # shouldn't happen per constraints but guard
                if w > 100000:
                    break
            if stop is not None and week_start > stop + timedelta(days=400):
                break
            if w > 300000:
                break
        dates.sort()
        if times is not None:
            dates = dates[:times]
    else:  # monthly
        count = 0
        n = 0
        while True:
            if times is not None and count >= times:
                break
            d = add_months(first, n * every)
            n += 1
            if d is None:
                # check if we should keep going - stop condition based on month progression
                # need upper bound on n
                if stop is not None:
                    # estimate if month of this n is already past stop
                    total_month = (first.month - 1) + n * every
                    year = first.year + total_month // 12
                    month = total_month % 12 + 1
                    if date(year, month, 1) > stop:
                        break
                if n > 3000:
                    break
                continue
            if d < first:
                continue
            if stop is not None and d >= stop:
                break
            dates.append(d)
            count += 1
            if n > 3000:
                break
    return dates

def solve(data):
    from_date = parse_date(data["from"])
    to_date = parse_date(data["to"])
    closed = set(data["closed"])
    rooms = {r["name"]: r for r in data["rooms"]}
    series_list = data["series"]
    
    all_bookings = []  # list of dicts with info needed
    
    for s_idx, s in enumerate(series_list):
        sid = s["id"]
        room = s["room"]
        priority = s["priority"]
        start_time = parse_time(s["start"])
        minutes = s["minutes"]
        skip_set = set(s.get("skip", []))
        moves = {m["date"]: m for m in s.get("moves", [])}
        
        dates = gen_series_dates(s)
        
        for idx, d in enumerate(dates):
            d_str = fmt_date(d)
            if d_str in skip_set:
                continue
            moved = False
            if d_str in moves:
                m = moves[d_str]
                actual_date = parse_date(m["to_date"])
                actual_start = parse_time(m["to_start"])
                moved = True
            else:
                actual_date = d
                actual_start = start_time
            
            # filter: closed or outside period
            actual_date_str = fmt_date(actual_date)
            if actual_date_str in closed:
                continue
            if actual_date < from_date or actual_date > to_date:
                continue
            
            all_bookings.append({
                "series_id": sid,
                "s_idx": s_idx,
                "room": room,
                "priority": priority,
                "moved": moved,
                "series_date": d,  # for moved, this is original date; for not moved, same as actual_date
                "actual_date": actual_date,
                "actual_start": actual_start,
                "minutes": minutes,
            })
    
    # sort for consideration order
    def consider_key(b):
        return (-b["priority"], 1 if b["moved"] else 0, b["s_idx"], b["series_date"])
    
    all_bookings.sort(key=consider_key)
    
    # process clashes per room
    granted_by_room = {}  # room -> list of granted bookings (with end time info)
    results = []
    
    for b in all_bookings:
        room = b["room"]
        gap = rooms[room]["gap"]
        start = b["actual_start"]
        end = start + b["minutes"]
        d = b["actual_date"]
        
        if room not in granted_by_room:
            granted_by_room[room] = []
        
        # check clash with all granted bookings in same room
        # need to consider bookings that might span across midnight into another day or from previous day
        clashing = []
        for g in granted_by_room[room]:
            g_start_dt = datetime.combine(g["actual_date"], datetime.min.time()) + timedelta(minutes=g["actual_start"])
            g_end_dt = g_start_dt + timedelta(minutes=g["minutes"])
            b_start_dt = datetime.combine(d, datetime.min.time()) + timedelta(minutes=start)
            b_end_dt = b_start_dt + timedelta(minutes=b["minutes"])
            
            # clash if overlap or gap between them < gap minutes
            # distance between them
            if b_start_dt >= g_end_dt:
                gap_actual = (b_start_dt - g_end_dt).total_seconds() / 60
                if gap_actual < gap:
                    clashing.append(g)
            elif g_start_dt >= b_end_dt:
                gap_actual = (g_start_dt - b_end_dt).total_seconds() / 60
                if gap_actual < gap:
                    clashing.append(g)
            else:
                clashing.append(g)
        
        if clashing:
            # find earliest starting one
            def start_dt(g):
                return datetime.combine(g["actual_date"], datetime.min.time()) + timedelta(minutes=g["actual_start"])
            clashing.sort(key=start_dt)
            blocked_by = clashing[0]["series_id"]
            granted = False
        else:
            granted = True
            blocked_by = None
            granted_by_room[room].append(b)
        
        results.append({
            "date": fmt_date(d),
            "start": fmt_time(start),
            "room": room,
            "series": b["series_id"],
            "granted": granted,
            "blocked_by": blocked_by,
            "_order": len(results),
        })
    
    # final sort: date, start, room, then original consideration order
    results.sort(key=lambda r: (r["date"], r["start"], r["room"], r["_order"]))
    
    for r in results:
        del r["_order"]
    
    return results
