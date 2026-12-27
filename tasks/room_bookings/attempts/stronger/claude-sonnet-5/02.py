import datetime
import json

def solve(data):
    from_d = datetime.date.fromisoformat(data["from"])
    to_d = datetime.date.fromisoformat(data["to"])
    closed = set(datetime.date.fromisoformat(d) for d in data["closed"])
    rooms = {r["name"]: r for r in data["rooms"]}
    series_list = data["series"]

    def parse_time(s):
        h, m = s.split(":")
        return int(h) * 60 + int(m)

    all_bookings = []  # list of dict with info needed

    for s_idx, s in enumerate(series_list):
        sid = s["id"]
        room = s["room"]
        priority = s["priority"]
        first = datetime.date.fromisoformat(s["first"])
        repeat = s["repeat"]
        every = s["every"]
        weekdays = s["weekdays"]
        times = s["times"]
        stop = datetime.date.fromisoformat(s["stop"]) if s["stop"] else None
        start_minutes = parse_time(s["start"])
        minutes = s["minutes"]
        skip = set(datetime.date.fromisoformat(d) for d in s["skip"])
        moves = {datetime.date.fromisoformat(m["date"]): m for m in s["moves"]}

        # generate series dates
        dates = []
        if repeat == "weekly":
            # calendar week of first: Monday of that week
            monday_of_first = first - datetime.timedelta(days=first.weekday())
            week_idx = 0
            count = 0
            while True:
                if times is not None and count >= times:
                    break
                week_start = monday_of_first + datetime.timedelta(weeks=week_idx * every)
                # generate dates for each weekday in this week
                week_dates = []
                for wd in sorted(weekdays):
                    d = week_start + datetime.timedelta(days=wd - 1)
                    week_dates.append(d)
                week_dates.sort()
                for d in week_dates:
                    if d < first:
                        continue
                    if times is not None and count >= times:
                        break
                    if stop is not None and d >= stop:
                        # once we hit stop, since dates grow monotonically within reasonable bounds, keep checking but this date excluded
                        continue
                    dates.append(d)
                    count += 1
                week_idx += 1
                # safety break condition - if beyond reasonable range
                if stop is not None:
                    # if week_start way past stop, and we have accumulated enough logic, break
                    if week_start > stop + datetime.timedelta(days=400):
                        break
                else:
                    if times is not None and count >= times:
                        break
                    # need times set or stop set effectively, else infinite - but problem guarantees dates within 1000 days apart from period dates probably bounded
                    if week_idx > 20000:
                        break
        else:  # monthly
            month_idx = 0
            count = 0
            # first's day of month
            day = first.day
            year = first.year
            month = first.month
            while True:
                if times is not None and count >= times:
                    break
                # compute year/month for this occurrence
                total_month = (month - 1) + month_idx * every
                y = year + total_month // 12
                m = total_month % 12 + 1
                # check if day valid in this month
                import calendar
                last_day = calendar.monthrange(y, m)[1]
                if day <= last_day:
                    d = datetime.date(y, m, day)
                    if d >= first:
                        if stop is not None and d >= stop:
                            pass
                        else:
                            dates.append(d)
                            count += 1
                month_idx += 1
                if stop is not None:
                    # estimate current date roughly
                    y_check = year + ((month - 1) + month_idx * every) // 12
                    m_check = ((month - 1) + month_idx * every) % 12 + 1
                    cur_approx = datetime.date(y_check, m_check, 1)
                    if cur_approx > stop + datetime.timedelta(days=400):
                        break
                else:
                    if times is not None and count >= times:
                        break
                    if month_idx > 15000:
                        break

        # now for each date, determine if skipped, moved, build booking
        for d in dates:
            if d in skip and d not in moves:
                continue
            if d in moves:
                mv = moves[d]
                if d in skip:
                    continue
                to_date = datetime.date.fromisoformat(mv["to_date"])
                to_start = parse_time(mv["to_start"])
                booking = {
                    "series_date": d,
                    "date": to_date,
                    "start": to_start,
                    "end": to_start + minutes,
                    "moved": True,
                    "sid": sid,
                    "s_idx": s_idx,
                    "priority": priority,
                    "room": room,
                }
            else:
                booking = {
                    "series_date": d,
                    "date": d,
                    "start": start_minutes,
                    "end": start_minutes + minutes,
                    "moved": False,
                    "sid": sid,
                    "s_idx": s_idx,
                    "priority": priority,
                    "room": room,
                }
            # filter by closed / period
            if booking["date"] < from_d or booking["date"] > to_d:
                continue
            if booking["date"] in closed:
                continue
            all_bookings.append(booking)

    # sort for consideration order
    def sort_key(b):
        return (-b["priority"], 1 if b["moved"] else 0, b["s_idx"], b["series_date"])

    all_bookings.sort(key=sort_key)

    # process clashes per room
    granted_bookings = {}  # room -> list of (start, end, sid)
    for room_name in rooms:
        granted_bookings[room_name] = []

    gaps = {r["name"]: r["gap"] for r in data["rooms"]}

    results = []
    for b in all_bookings:
        room = b["room"]
        gap = gaps[room]
        start = b["start"]
        end = b["end"]
        clashing = []
        for (gstart, gend, gsid) in granted_bookings[room]:
            # clash if overlap or gap not satisfied
            # need gap minutes between end of one and start of other
            if start < gend + gap and gstart < end + gap:
                clashing.append((gstart, gsid))
        if clashing:
            clashing.sort(key=lambda x: x[0])
            blocked_by = clashing[0][1]
            granted = False
        else:
            blocked_by = None
            granted = True
            granted_bookings[room].append((start, end, b["sid"]))

        results.append({
            "date": b["date"],
            "start": b["start"],
            "room": room,
            "series": b["sid"],
            "granted": granted,
            "blocked_by": blocked_by,
            "_order": len(results),
        })

    def fmt_time(m):
        return f"{m//60:02d}:{m%60:02d}"

    for r in results:
        r["_date_obj"] = r["date"]
        r["date"] = r["date"].isoformat()
        r["start"] = fmt_time(r["start"])

    results.sort(key=lambda r: (r["_date_obj"], r["start"], r["room"], r["_order"]))

    output = []
    for r in results:
        output.append({
            "date": r["date"],
            "start": r["start"],
            "room": r["room"],
            "series": r["series"],
            "granted": r["granted"],
            "blocked_by": r["blocked_by"],
        })

    return output
