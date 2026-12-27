from datetime import date, timedelta, datetime

def parse_date(s):
    return date.fromisoformat(s)

def parse_time(s):
    h, m = s.split(':')
    return int(h) * 60 + int(m)

def fmt_time(m):
    return f"{m // 60:02d}:{m % 60:02d}"

def solve(data):
    from_d = parse_date(data["from"])
    to_d = parse_date(data["to"])
    closed = set(parse_date(d) for d in data["closed"])
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    series_list = data["series"]

    # safety cutoff: all input dates are within 1000 days of each other,
    # so any series date that matters (within period, or affected by skip/moves)
    # must lie within this range.
    cutoff = to_d + timedelta(days=1050)

    all_bookings = []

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

        found_dates = []

        if repeat == "weekly":
            first_weekday = first.isoweekday()
            monday_of_first_week = first - timedelta(days=first_weekday - 1)

            week_offset = 0
            iterations = 0
            safety_limit = 300000
            sorted_weekdays = sorted(weekdays)

            while True:
                iterations += 1
                if iterations > safety_limit:
                    break
                week_start = monday_of_first_week + timedelta(weeks=week_offset)

                if week_start > cutoff:
                    break

                week_dates = []
                for wd in sorted_weekdays:
                    d = week_start + timedelta(days=wd - 1)
                    if d >= first:
                        week_dates.append(d)
                week_dates.sort()

                stop_hit = False
                for d in week_dates:
                    if stop_d is not None and d >= stop_d:
                        stop_hit = True
                        continue
                    found_dates.append(d)
                    if times is not None and len(found_dates) >= times:
                        break
                if times is not None and len(found_dates) >= times:
                    break
                if stop_d is not None and week_start > stop_d:
                    break

                week_offset += every

        elif repeat == "monthly":
            day_of_month = first.day
            month0 = first.month
            year0 = first.year

            k = 0
            iterations = 0
            safety_limit = 300000

            while True:
                iterations += 1
                if iterations > safety_limit:
                    break
                total_month_idx = (year0 * 12 + (month0 - 1)) + k * every
                yr = total_month_idx // 12
                mo = total_month_idx % 12 + 1

                try:
                    approx_first_of_month = date(yr, mo, 1)
                except ValueError:
                    approx_first_of_month = None

                if approx_first_of_month is not None and approx_first_of_month > cutoff:
                    break

                valid = True
                try:
                    d = date(yr, mo, day_of_month)
                except ValueError:
                    valid = False
                    d = None

                if valid and d >= first:
                    if stop_d is not None and d >= stop_d:
                        break
                    found_dates.append(d)
                    if times is not None and len(found_dates) >= times:
                        break

                if stop_d is not None and approx_first_of_month is not None and approx_first_of_month > stop_d:
                    break

                k += 1

        dates = found_dates

        for d in dates:
            if d in moves:
                to_date, to_start = moves[d]
                actual_date = to_date
                actual_start = to_start
                is_moved = True
                orig_date = d
            else:
                if d in skip:
                    continue
                actual_date = d
                actual_start = start_min
                is_moved = False
                orig_date = d

            if actual_date < from_d or actual_date > to_d:
                continue
            if actual_date in closed:
                continue

            all_bookings.append({
                "sid": sid,
                "room": room,
                "priority": priority,
                "s_idx": s_idx,
                "orig_date": orig_date,
                "date": actual_date,
                "start": actual_start,
                "minutes": minutes,
                "is_moved": is_moved,
            })

    all_bookings.sort(key=lambda b: (-b["priority"], b["is_moved"], b["s_idx"], b["orig_date"]))

    def abs_start(b):
        return datetime.combine(b["date"], datetime.min.time()) + timedelta(minutes=b["start"])

    def abs_end(b):
        return abs_start(b) + timedelta(minutes=b["minutes"])

    granted_by_room = {r: [] for r in rooms}

    results = []
    order_idx = 0

    for b in all_bookings:
        room = b["room"]
        gap = rooms[room]
        bs = abs_start(b)
        be = abs_end(b)
        gap_td = timedelta(minutes=gap)

        blocked_by = None
        blocked_start = None

        for (gs, ge, gsid) in granted_by_room[room]:
            if not (be + gap_td <= gs or ge + gap_td <= bs):
                if blocked_by is None or gs < blocked_start:
                    blocked_by = gsid
                    blocked_start = gs

        granted = blocked_by is None

        if granted:
            granted_by_room[room].append((bs, be, b["sid"]))

        results.append({
            "date": b["date"].isoformat(),
            "start": fmt_time(b["start"]),
            "room": room,
            "series": b["sid"],
            "granted": granted,
            "blocked_by": blocked_by,
            "_sort_date": b["date"],
            "_sort_start": b["start"],
            "_order_idx": order_idx,
        })
        order_idx += 1

    results.sort(key=lambda r: (r["_sort_date"], r["_sort_start"], r["room"], r["_order_idx"]))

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
