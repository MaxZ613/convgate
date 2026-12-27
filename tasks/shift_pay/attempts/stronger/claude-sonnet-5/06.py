from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = data["employees"]
    shifts = data["shifts"]

    off_str = site["utc_offset"]
    sign = 1 if off_str[0] == '+' else -1
    oh, om = off_str[1:].split(":")
    offset = timedelta(hours=sign*int(oh), minutes=sign*int(om))

    holidays = set(site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in employees}

    def parse_dt(s):
        # YYYY-MM-DDTHH:MMZ
        return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                         int(s[11:13]), int(s[14:16]), tzinfo=timezone.utc)

    # per employee list of minute start datetimes (site time) in order, with holiday flag
    emp_minutes = {e["id"]: [] for e in employees}

    for sh in shifts:
        emp = sh["employee"]
        start = parse_dt(sh["start"])
        end = parse_dt(sh["end"])
        total_minutes = int((end - start).total_seconds() // 60)
        # determine break
        if total_minutes > break_after:
            paid_count = total_minutes - break_minutes
        else:
            paid_count = total_minutes
        # minutes 0..paid_count-1 are paid (break is last break_minutes)
        for i in range(paid_count):
            minute_start_utc = start + timedelta(minutes=i)
            site_time = minute_start_utc + offset
            emp_minutes[emp].append(site_time)

    def week_sunday(dt):
        # dt is a date-like datetime in site time, find the Sunday of that week
        # Python weekday(): Monday=0 ... Sunday=6
        days_since_sunday = (dt.weekday() + 1) % 7
        sunday_date = dt.date() - timedelta(days=days_since_sunday)
        return sunday_date

    def is_night(dt):
        h = dt.hour
        return h >= 22 or h < 6

    def date_str(d):
        return d.strftime("%Y-%m-%d")

    results = {}  # (week_str, employee) -> dict

    for emp_id, minute_list in emp_minutes.items():
        if not minute_list:
            continue
        minute_list.sort()
        rate = rates[emp_id]
        # group by week, process in chronological order (since sorted) to assign overtime
        # need to track per-week count of non-holiday paid minutes used so far
        week_regular_used = {}  # week_str -> count of non-holiday paid minutes counted so far

        # accumulate per (week, employee) totals
        week_data = {}  # week_str -> {"paid":0, "overtime":0, "pay": Decimal}

        for dt in minute_list:
            d = date_str(dt.date())
            is_hol = d in holidays
            wk = week_sunday(dt)
            wk_str = date_str(wk)

            if wk_str not in week_regular_used:
                week_regular_used[wk_str] = 0
            if wk_str not in week_data:
                week_data[wk_str] = {"paid": 0, "overtime": 0, "pay": Decimal(0)}

            is_ot = False
            if not is_hol:
                if week_regular_used[wk_str] >= weekly_limit:
                    is_ot = True
                week_regular_used[wk_str] += 1

            # determine percent extra: max of applicable
            night = is_night(dt)
            applicable = [0]
            if night:
                applicable.append(night_percent)
            if is_ot:
                applicable.append(overtime_percent)
            if is_hol:
                applicable.append(holiday_percent)
            pct = max(applicable)

            base = Decimal(rate) / Decimal(60)
            amount = base * (Decimal(100 + pct) / Decimal(100))

            week_data[wk_str]["paid"] += 1
            if is_ot:
                week_data[wk_str]["overtime"] += 1
            week_data[wk_str]["pay"] += amount

        for wk_str, d in week_data.items():
            pay_cents = d["pay"].quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            results[(wk_str, emp_id)] = {
                "week": wk_str,
                "employee": emp_id,
                "paid_minutes": d["paid"],
                "overtime_minutes": d["overtime"],
                "pay": int(pay_cents)
            }

    def sort_key(item):
        (wk, emp), val = item
        def emp_key(s):
            return [(0, c) if c.isdigit() else (1, c) for c in s]
        return (wk, emp_key(emp))

    sorted_items = sorted(results.items(), key=sort_key)
    return [v for k, v in sorted_items]
