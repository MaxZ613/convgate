from datetime import date as Date, timedelta, datetime

def parse_date(s):
    y, m, d = map(int, s.split('-'))
    return Date(y, m, d)

def parse_time(s):
    h, m = map(int, s.split(':'))
    return h * 60 + m

def fmt_date(d):
    return d.isoformat()

def fmt_time(t):
    return f"{t // 60:02d}:{t % 60:02d}"

def add_months(d, n):
    # add n months to date d, return None if day doesn't exist
    total = d.month - 1 + n
    y = d.year + total // 12
    m = total % 12 + 1
    try:
        return Date(y, m, d.day)
    except ValueError:
        return None

def solve(data):
    period_from = parse_date(data["from"])
    period_to = parse_date(data["to"])
    closed = set(parse_date(s) for s in data["closed"])
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    series_list = data["series"]

    all_bookings = []  # list of dict with info

    for idx, s in enumerate(series_list):
        sid = s["id"]
        room = s["room"]
        priority = s["priority"]
        first = parse_date(s["first"])
        repeat = s["repeat"]
        every = s["every"]
        weekdays = set(s.get("weekdays", []))
        times = s.get("times")
        stop = s.get("stop")
        stop_date = parse_date(stop) if stop else None
        start_time = parse_time(s["start"])
        minutes = s["minutes"]
        skip = set(parse_date(x) for x in s.get("skip", []))
        moves = {}
        for mv in s.get("moves", []):
            moves[parse_date(mv["date"])] = (parse_date(mv["to_date"]), parse_time(mv["to_start"]))

        # generate dates of series
        dates = []
        if repeat == "weekly":
            # find monday of the week containing first
            first_monday = first - timedelta(days=first.weekday())  # Monday=0
            # weeks: first_monday, first_monday + every*7, ...
            # need to generate enough weeks until stop_date or times exhausted
            # determine upper bound
            if stop_date is not None:
                upper = stop_date
            else:
                upper = period_to
            # also need to go possibly beyond period_to if moves push into period? No, dates of series unaffected by moves range
            # but we only care about dates before stop and up to times; also bookings could be moved to within period even if date itself is outside period - but date must still be <= upper based on stop
            # we need enough weeks to cover up to max(upper, period_to) to be safe, but also times limit
            # Let's generate week by week until we exceed some reasonable bound
            # bound: the max of period_to and stop_date (if exists), but also need from before first
            # We also need all series dates even if moved far - but moves can only move existing series dates
            # need bound far enough - the problem says dates within at most 1000 days apart overall, times max 200
            max_bound = period_to
            if stop_date is not None and stop_date > max_bound:
                max_bound = stop_date
            # extend a bit beyond for safety but stop should cut off
            count = 0
            week_idx = 0
            while True:
                week_start = first_monday + timedelta(weeks=week_idx * every)
                if week_start > max_bound + timedelta(days=400):
                    break
                for wd in sorted(weekdays):
                    d = week_start + timedelta(days=wd - 1)
                    if d < first:
                        continue
                    if stop_date is not None and d >= stop_date:
                        continue
                    dates.append(d)
                week_idx += 1
                if times is not None and len(dates) >= times:
                    # might have added extra in same week iteration beyond times, truncate later
                    if week_start > max_bound:
                        break
                if week_start > max_bound and (times is None or len(dates) >= times):
                    break
                if week_start > max_bound + timedelta(days=60):
                    break
            dates.sort()
            if times is not None:
                dates = dates[:times]
        else:  # monthly
            max_bound = period_to
            if stop_date is not None and stop_date > max_bound:
                max_bound = stop_date
            month_idx = 0
            count = 0
            while True:
                d = add_months(first, month_idx * every)
                if d is not None:
                    cur_bound_check = d
                else:
                    cur_bound_check = add_months(first, month_idx * every) 
                # determine if we should stop iterating
                # estimate date even if None, using approx date for bound check
                approx_year = first.year + (first.month - 1 + month_idx*every) // 12
                approx_month = (first.month - 1 + month_idx*every) % 12 + 1
                approx_date = Date(approx_year, approx_month, 1)
                if approx_date > max_bound + timedelta(days=65):
                    break
                if d is not None:
                    if d < first:
                        pass
                    elif stop_date is not None and d >= stop_date:
                        pass
                    else:
                        dates.append(d)
                        count += 1
                if times is not None and count >= times:
                    break
                month_idx += 1
                if month_idx > 3000:
                    break
            dates.sort()
            if times is not None:
                dates = dates[:times]

        # now create bookings
        for d in dates:
            is_skipped = d in skip
            moved = False
            orig_date = d
            if d in moves:
                to_date, to_start = moves[d]
                booking_date = to_date
                booking_start = to_start
                moved = True
            else:
                booking_date = d
                booking_start = start_time
            if is_skipped:
                continue
            # filter by closed/period
            if booking_date < period_from or booking_date > period_to:
                continue
            if booking_date in closed:
                continue
            end = booking_start + minutes
            all_bookings.append({
                "series_idx": idx,
                "series_id": sid,
                "room": room,
                "priority": priority,
                "moved": moved,
                "orig_date": orig_date,
                "date": booking_date,
                "start": booking_start,
                "end": end,
            })

    # sort for consideration order
    def consider_key(b):
        return (-b["priority"], 1 if b["moved"] else 0, b["series_idx"], b["orig_date"])

    all_bookings.sort(key=consider_key)

    # process clashes per room
    granted_by_room = {}  # room -> list of granted bookings (with end, start, gap applied)
    results = []

    for b in all_bookings:
        room = b["room"]
        gap = rooms.get(room, 0)
        granted_list = granted_by_room.setdefault(room, [])
        clash_with = None
        clash_start = None
        for g in granted_list:
            # check clash: overlap or less than gap minutes between
            # b start/end vs g start/end, same day assumed but could span - using absolute minutes via date+time
            b_start_abs = (b["date"] - period_from).days * 1440 + b["start"]
            b_end_abs = (b["date"] - period_from).days * 1440 + b["end"]
            g_start_abs = (g["date"] - period_from).days * 1440 + g["start"]
            g_end_abs = (g["date"] - period_from).days * 1440 + g["end"]
            # clash if overlap or gap between them < gap minutes
            if b_start_abs < g_end_abs and g_start_abs < b_end_abs:
                clash = True
            else:
                if b_start_abs >= g_end_abs:
                    diff = b_start_abs - g_end_abs
                else:
                    diff = g_start_abs - b_end_abs
                clash = diff < gap
            if clash:
                if clash_with is None or g_start_abs < clash_start:
                    clash_with = g["series_id"]
                    clash_start = g_start_abs
        granted = clash_with is None
        if granted:
            granted_list.append(b)
        results.append({
            "date": fmt_date(b["date"]),
            "start": fmt_time(b["start"]),
            "room": b["room"],
            "series": b["series_id"],
            "granted": granted,
            "blocked_by": None if granted else clash_with,
            "_sort_date": b["date"],
            "_sort_start": b["start"],
            "_orig_order": all_bookings.index(b) if False else 0,
        })

    # need stable ordering: by date, start, room, then consideration order
    for i, r in enumerate(results):
        r["_seq"] = i

    results.sort(key=lambda r: (r["_sort_date"], r["_sort_start"], r["room"], r["_seq"]))

    final = []
    for r in results:
        final.append({
            "date": r["date"],
            "start": r["start"],
            "room": r["room"],
            "series": r["series"],
            "granted": r["granted"],
            "blocked_by": r["blocked_by"],
        })

    return final
