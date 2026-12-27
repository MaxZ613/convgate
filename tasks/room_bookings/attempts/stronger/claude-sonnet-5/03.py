from datetime import date, datetime, timedelta

def parse_date(s):
    y, m, d = map(int, s.split('-'))
    return date(y, m, d)

def parse_time(s):
    h, m = map(int, s.split(':'))
    return h * 60 + m

def fmt_date(d):
    return d.isoformat()

def fmt_time(m):
    return f"{m // 60:02d}:{m % 60:02d}"

def solve(data):
    period_from = parse_date(data["from"])
    period_to = parse_date(data["to"])
    closed = set(parse_date(s) for s in data["closed"])
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    series_list = data["series"]

    all_bookings = []  # each: dict with series_idx, series_id, room, priority, moved(bool), series_date, date, start, minutes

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
        stop_date = parse_date(stop) if stop else None
        start_min = parse_time(s["start"])
        minutes = s["minutes"]
        skip = set(parse_date(x) for x in s.get("skip", []))
        moves = {}
        for mv in s.get("moves", []):
            moves[parse_date(mv["date"])] = (parse_date(mv["to_date"]), parse_time(mv["to_start"]))

        # Generate series dates
        dates = []

        if repeat == "weekly":
            # calendar week of first: Monday to Sunday
            first_weekday = first.isoweekday()  # 1=Mon..7=Sun
            monday_of_first_week = first - timedelta(days=first_weekday - 1)
            wd_set = sorted(weekdays)

            # We need to generate weeks: week 0 = monday_of_first_week, then every `every` weeks after
            # For each such week, for each weekday in weekdays, compute the date
            # Only include if >= first, and apply stop/times limits progressively
            # We need to generate in a bounded manner - since dates can be up to 1000 days apart,
            # and times up to 200, we generate enough weeks.

            max_days_needed = 2000  # safety margin
            week_idx = 0
            candidates = []
            # bound number of weeks to generate: enough to cover period_to or stop_date or times
            # Determine an upper bound on date range needed
            far_future = max(period_to, stop_date) if stop_date else period_to
            # extend a bit beyond to be safe, but also respect times count
            # We'll iterate weeks until we exceed some safe bound
            max_week_iter = 3000  # safety, each each iteration multiple weekdays
            count_generated = 0
            w = 0
            while True:
                week_monday = monday_of_first_week + timedelta(weeks=w * every)
                if week_monday > far_future + timedelta(days=400) and w > 0:
                    break
                for wd in wd_set:
                    d = week_monday + timedelta(days=wd - 1)
                    if d >= first:
                        candidates.append(d)
                w += 1
                if w > max_week_iter:
                    break
            candidates.sort()
            dates = candidates

        elif repeat == "monthly":
            day_of_month = first.day
            # generate months: first.month + k*every for k=0,1,2,...
            y0, m0 = first.year, first.month
            far_future = max(period_to, stop_date) if stop_date else period_to
            max_months_needed = 2500
            k = 0
            dates_list = []
            while True:
                total_month_index = (m0 - 1) + k * every
                yy = y0 + total_month_index // 12
                mm = total_month_index % 12 + 1
                # check if day_of_month valid in this month
                import calendar
                last_day = calendar.monthrange(yy, mm)[1]
                if day_of_month <= last_day:
                    d = date(yy, mm, day_of_month)
                    if d >= first:
                        dates_list.append(d)
                # stopping condition
                # estimate current date roughly
                if d if day_of_month <= last_day else date(yy, mm, last_day) > far_future + timedelta(days=400):
                    if k > 0:
                        break
                k += 1
                if k > max_months_needed:
                    break
            dates = dates_list

        # Apply stop and times limits
        if stop_date is not None:
            dates = [d for d in dates if d < stop_date]
        if times is not None:
            dates = dates[:times]

        # Now for each series date, determine actual booking (date/start after move), unless skipped
        for sd in dates:
            if sd in skip:
                continue
            moved = False
            if sd in moves:
                to_date, to_start = moves[sd]
                b_date = to_date
                b_start = to_start
                moved = True
            else:
                b_date = sd
                b_start = start_min

            # Filter: closed or outside period
            if b_date < period_from or b_date > period_to:
                continue
            if b_date in closed:
                continue

            all_bookings.append({
                "series_idx": s_idx,
                "series_id": sid,
                "room": room,
                "priority": priority,
                "moved": moved,
                "series_date": sd,
                "date": b_date,
                "start": b_start,
                "minutes": minutes,
            })

    # Sort for granting order:
    # 1. higher priority first
    # 2. not moved before moved
    # 3. series order (index in series list)
    # 4. series date earliest first
    def grant_key(b):
        return (-b["priority"], 1 if b["moved"] else 0, b["series_idx"], b["series_date"])

    ordered = sorted(all_bookings, key=grant_key)

    # For each ordering, track granted bookings per room, check clashes
    # granted_per_room[room] = list of (start_min_abs, end_min_abs, series_id)
    # Use absolute minutes since period_from as epoch to compare across days easily
    def abs_start(b):
        days = (b["date"] - period_from).days
        return days * 24 * 60 + b["start"]

    granted_per_room = {r: [] for r in rooms}

    results = []  # will store dict with all info, assign granted/blocked_by here, plus original info for final sort

    for b in ordered:
        room = b["room"]
        gap = rooms[room]
        bstart = abs_start(b)
        bend = bstart + b["minutes"]

        # check clash against granted bookings in same room
        clashing = []
        for g in granted_per_room[room]:
            gstart, gend, gseries = g
            # clash if overlap or gap violation
            # no clash if bend + gap <= gstart or gend + gap <= bstart
            if bend + gap <= gstart or gend + gap <= bstart:
                continue
            else:
                clashing.append(g)

        if clashing:
            # find earliest starting one
            clashing.sort(key=lambda g: g[0])
            blocked_by = clashing[0][2]
            granted = False
        else:
            granted = True
            blocked_by = None
            granted_per_room[room].append((bstart, bend, b["series_id"]))

        results.append({
            "date": fmt_date(b["date"]),
            "start": fmt_time(b["start"]),
            "room": room,
            "series": b["series_id"],
            "granted": granted,
            "blocked_by": blocked_by,
            "_sort_date": b["date"],
            "_sort_start": b["start"],
            "_sort_room": room,
            "_order_considered": len(results),
        })

    # Final output order: by date, then start, then room, then order considered
    final_sorted = sorted(results, key=lambda r: (r["_sort_date"], r["_sort_start"], r["_sort_room"], r["_order_considered"]))

    output = []
    for r in final_sorted:
        output.append({
            "date": r["date"],
            "start": r["start"],
            "room": r["room"],
            "series": r["series"],
            "granted": r["granted"],
            "blocked_by": r["blocked_by"],
        })

    return output
