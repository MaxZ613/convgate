import json
from datetime import date, datetime, timedelta

def solve(data):
    calendars = {c["id"]: c for c in data["calendars"]}
    exceptions = {}  # (cal, day) -> runs
    for e in data["exceptions"]:
        exceptions[(e["calendar"], e["day"])] = e["runs"]
    holidays = set(data["holidays"])
    trips = data["trips"]
    updates = {}  # (trip, day) -> delay or None, but need to know presence
    for u in data["updates"]:
        updates[(u["trip"], u["day"])] = u["delay"]

    now_str = data["now"]
    now_dt = datetime.strptime(now_str, "%Y-%m-%d %H:%M")
    within = data["within"]
    per_line = data["per_line"]

    weekday_names = ["mon","tue","wed","thu","fri","sat","sun"]

    def parse_date(s):
        return datetime.strptime(s, "%Y-%m-%d").date()

    def calendar_runs(cal_id, day):
        key = (cal_id, day.isoformat())
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        from_d = parse_date(cal["from"])
        to_d = parse_date(cal["to"])
        if day < from_d or day > to_d:
            return False
        if day.isoformat() in holidays:
            wd = "sun"
        else:
            wd = weekday_names[day.weekday()]
        return wd in cal["weekdays"]

    # window end
    window_end = now_dt + timedelta(minutes=within)

    # Determine range of service days to check.
    # A service day's departures can span from day 00:00 to day+1 05:59 (29:59 max)
    # We need service days such that some departure's planned time (service_day + offset)
    # falls in a range that could produce expected times within (now, window_end]
    # delay can be up to 600 minutes (10 hours) early? delay range -60 to 600
    # expected = planned + delay (delay could be negative meaning early, down to -60)
    # So planned time range of interest: window could shift by up to 600 minutes late or -60 early... 
    # but also planned itself could be way before now_dt but with large delay... no, "later than now" uses expected.
    # expected = planned_datetime + delay minutes. We need now < expected <= window_end
    # => planned_datetime must be in (now - delay, window_end - delay] for some delay in [-60,600] possibly, or no delay (0)
    # To be safe, scan a window of service days from (now_dt.date() - a few days) to (window_end.date() + a few days)
    # considering delay range -60..600 minutes = -1h to +10h, and service day offset up to +29:59 from day start (so up to ~30h after day start)
    # Let's just scan service days in range: start = now_dt.date() - 3 days, end = window_end.date() + 3 days
    # This is generous enough given constraints.

    start_day = now_dt.date() - timedelta(days=3)
    end_day = window_end.date() + timedelta(days=3)

    departures = []  # list of dicts

    def time_to_minutes(s):
        h, m = s.split(":")
        return int(h) * 60 + int(m)

    for trip in trips:
        trip_id = trip["id"]
        line = trip["line"]
        cal_id = trip["calendar"]
        first_min = time_to_minutes(trip["first"])
        last_min = time_to_minutes(trip["last"])
        every = trip["every"]

        # generate planned offsets
        offsets = []
        t = first_min
        while t <= last_min:
            offsets.append(t)
            t += every

        d = start_day
        while d <= end_day:
            if calendar_runs(cal_id, d):
                day_str = d.isoformat()
                upd_key = (trip_id, day_str)
                has_update = upd_key in updates
                delay = updates.get(upd_key, None) if has_update else None
                cancelled = has_update and delay is None

                for off in offsets:
                    planned_dt = datetime.combine(d, datetime.min.time()) + timedelta(minutes=off)
                    if cancelled:
                        expected_dt = None
                    elif has_update and delay is not None and delay < 0:
                        # early - wait at stop - expected at planned time
                        expected_dt = planned_dt
                    elif has_update and delay is not None:
                        expected_dt = planned_dt + timedelta(minutes=delay)
                    else:
                        expected_dt = planned_dt

                    if cancelled:
                        on_board = False  # cancelled only shown if... wait, "a departure is on the board if expected... cancelled uses planned instead"
                        # check using planned_dt
                        check_dt = planned_dt
                    else:
                        check_dt = expected_dt

                    if check_dt > now_dt and check_dt <= window_end:
                        on_board = True
                    else:
                        on_board = False

                    if on_board:
                        departures.append({
                            "line": line,
                            "trip": trip_id,
                            "day": day_str,
                            "day_date": d,
                            "planned_min": off,
                            "planned_dt": planned_dt,
                            "expected_dt": expected_dt,
                            "cancelled": cancelled,
                        })
            d += timedelta(days=1)

    # sort: by planned time (datetime), then line, then trip id, then service day
    def sort_key(dep):
        return (dep["planned_dt"], dep["line"], dep["trip"], dep["day_date"])

    departures.sort(key=sort_key)

    # apply per_line limit, excluding cancelled from count
    line_counts = {}
    result = []
    for dep in departures:
        line = dep["line"]
        if dep["cancelled"]:
            result.append(dep)
        else:
            cnt = line_counts.get(line, 0)
            if cnt < per_line:
                result.append(dep)
                line_counts[line] = cnt + 1
            # else dropped

    # Now need to re-sort result in board order (it should already be in order since we processed in sorted order)
    # but the filtering doesn't change order since we iterate in sorted order and just skip some.

    output = []
    for dep in result:
        planned_dt = dep["planned_dt"]
        planned_str = planned_dt.strftime("%H:%M")
        if dep["cancelled"]:
            expected_str = None
        else:
            expected_dt = dep["expected_dt"]
            expected_str = expected_dt.strftime("%H:%M")
        output.append({
            "line": dep["line"],
            "trip": dep["trip"],
            "day": dep["day"],
            "planned": planned_str,
            "expected": expected_str,
        })

    return output
