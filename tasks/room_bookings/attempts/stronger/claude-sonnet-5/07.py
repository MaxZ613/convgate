from datetime import date, time, timedelta
import json

def parse_date(s):
    y, m, d = map(int, s.split('-'))
    return date(y, m, d)

def parse_time(s):
    h, m = map(int, s.split(':'))
    return h * 60 + m

def fmt_date(d):
    return d.isoformat()

def fmt_time(mins):
    h = mins // 60
    m = mins % 60
    return f"{h:02d}:{m:02d}"

def solve(data):
    period_from = parse_date(data["from"])
    period_to = parse_date(data["to"])
    closed = set(parse_date(s) for s in data["closed"])
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    series_list = data["series"]

    all_bookings = []  # each: dict with keys for processing

    for s_idx, s in enumerate(series_list):
        sid = s["id"]
        room = s["room"]
        priority = s["priority"]
        first = parse_date(s["first"])
        repeat = s["repeat"]
        every = s["every"]
        weekdays = s.get("weekdays", [])
        times_limit = s.get("times")
        stop = s.get("stop")
        stop_date = parse_date(stop) if stop else None
        start_min = parse_time(s["start"])
        minutes = s["minutes"]
        skip = set(parse_date(x) for x in s.get("skip", []))
        moves = {parse_date(m["date"]): m for m in s.get("moves", [])}

        # generate series dates
        series_dates = []

        if repeat == "weekly":
            # calendar week of first: Monday of that week
            first_monday = first - timedelta(days=first.weekday())  # weekday() Mon=0
            # weekdays: 1=Mon..7=Sun -> convert to 0-based offset
            wdays_sorted = sorted(weekdays)
            week_num = 0
            count = 0
            # iterate weeks until we exceed limits
            # need upper bound; use a reasonable max based on stop or times or period
            # We'll iterate week by week, generating candidate dates, check against first/stop/times
            current_week_start = first_monday
            done = False
            while not done:
                for wd in wdays_sorted:
                    cand = current_week_start + timedelta(days=wd - 1)
                    if cand < first:
                        continue
                    if stop_date is not None and cand >= stop_date:
                        done = True
                        break
                    series_dates.append(cand)
                    count += 1
                    if times_limit is not None and count >= times_limit:
                        done = True
                        break
                if done:
                    break
                current_week_start += timedelta(days=7 * every)
                # safety bound: if too many iterations without finding anything matching
                # (shouldn't loop forever since weeks are evenly spaced)
                if current_week_start.year > 2200:
                    break
        else:  # monthly
            day_of_month = first.day
            month_first = first.month
            year_first = first.year
            count = 0
            idx = 0
            done = False
            while not done:
                total_month = (year_first - 1) * 12 + (month_first - 1) + idx * every
                y = total_month // 12 + 1
                m = total_month % 12 + 1
                idx += 1
                # check day exists in month
                try:
                    cand = date(y, m, day_of_month)
                except ValueError:
                    if y > 2200:
                        break
                    continue
                if cand < first:
                    if y > 2200:
                        break
                    continue
                if stop_date is not None and cand >= stop_date:
                    break
                series_dates.append(cand)
                count += 1
                if times_limit is not None and count >= times_limit:
                    break
                if y > 2200:
                    break

        # sort just in case (should be already sorted)
        series_dates.sort()

        # build bookings
        for sdate in series_dates:
            if sdate in skip:
                continue
            moved = False
            if sdate in moves:
                mv = moves[sdate]
                b_date = parse_date(mv["to_date"])
                b_start = parse_time(mv["to_start"])
                moved = True
            else:
                b_date = sdate
                b_start = start_min

            if b_date in closed:
                continue
            if b_date < period_from or b_date > period_to:
                continue

            all_bookings.append({
                "series_idx": s_idx,
                "series_id": sid,
                "room": room,
                "priority": priority,
                "moved": moved,
                "series_date": sdate,  # for sorting within series; for moved use original date
                "date": b_date,
                "start": b_start,
                "end": b_start + minutes,
                "gap": rooms[room],
            })

    # sort for consideration order
    def consider_key(b):
        return (-b["priority"], b["moved"], b["series_idx"], b["series_date"])

    consideration_order = sorted(range(len(all_bookings)), key=lambda i: consider_key(all_bookings[i]))

    # process granting
    granted_bookings_by_room = {}  # room -> list of (start, end, series_id, index)
    results = [None] * len(all_bookings)

    for i in consideration_order:
        b = all_bookings[i]
        room = b["room"]
        gap = b["gap"]
        start = b["start"]
        end = b["end"]

        clashing = []
        if room in granted_bookings_by_room:
            for (g_start, g_end, g_sid) in granted_bookings_by_room[room]:
                # clash if overlap or gap between end of one and start of other < gap
                # determine if they clash
                # two bookings clash if they overlap, or the gap between them < required gap
                if start < g_end and g_start < end:
                    clashing.append((g_start, g_sid))
                else:
                    if start >= g_end:
                        diff = start - g_end
                    else:
                        diff = g_start - end
                    if diff < gap:
                        clashing.append((g_start, g_sid))

        if clashing:
            # blocked by earliest starting granted booking
            clashing.sort(key=lambda x: x[0])
            blocked_by = clashing[0][1]
            results[i] = {
                "date": fmt_date(b["date"]),
                "start": fmt_time(b["start"]),
                "room": room,
                "series": b["series_id"],
                "granted": False,
                "blocked_by": blocked_by,
            }
        else:
            granted_bookings_by_room.setdefault(room, []).append((start, end, b["series_id"]))
            results[i] = {
                "date": fmt_date(b["date"]),
                "start": fmt_time(b["start"]),
                "room": room,
                "series": b["series_id"],
                "granted": True,
                "blocked_by": None,
            }

    # now sort output by date, start, room, then original consideration order
    # need stable sort - create index for consideration order
    order_index = [0] * len(all_bookings)
    for pos, i in enumerate(consideration_order):
        order_index[i] = pos

    final_indices = sorted(range(len(all_bookings)), key=lambda i: (
        all_bookings[i]["date"], all_bookings[i]["start"], all_bookings[i]["room"], order_index[i]
    ))

    output = [results[i] for i in final_indices]
    return output
