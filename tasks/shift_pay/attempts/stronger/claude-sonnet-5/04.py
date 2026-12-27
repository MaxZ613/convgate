from datetime import datetime, timedelta, date, timezone
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = data["employees"]
    shifts = data["shifts"]

    offset_str = site["utc_offset"]
    sign = 1 if offset_str[0] == '+' else -1
    oh, om = offset_str[1:].split(':')
    offset_minutes = sign * (int(oh) * 60 + int(om))
    offset_td = timedelta(minutes=offset_minutes)

    holidays = set(site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]

    rate_map = {e["id"]: e["rate"] for e in employees}

    def parse_utc(s):
        # format YYYY-MM-DDTHH:MMZ
        dt = datetime.strptime(s, "%Y-%m-%dT%H:%MZ")
        return dt

    def to_site(dt):
        return dt + offset_td

    def week_sunday(d):
        # d is a date object; find the Sunday <= d
        # Python weekday(): Monday=0 ... Sunday=6
        wd = (d.weekday() + 1) % 7  # Sunday=0, Monday=1, ..., Saturday=6
        return d - timedelta(days=wd)

    # Collect per-employee minute-level info
    # For each employee, build list of paid minutes with their site datetime, in shift order
    emp_shifts = {}
    for s in shifts:
        emp_shifts.setdefault(s["employee"], []).append(s)

    for emp_id in emp_shifts:
        emp_shifts[emp_id].sort(key=lambda s: s["start"])

    # result accumulator: (week_str, employee) -> dict with paid_minutes, overtime_minutes, pay (Decimal)
    results = {}

    for emp_id, slist in emp_shifts.items():
        rate = rate_map[emp_id]
        # per-week minute counter for overtime calc, processed in chronological order across all shifts
        # weekly_limit counts non-holiday paid minutes in order worked
        week_regular_used = {}  # week_str -> minutes used so far (non-holiday)
        
        # accumulate per week: paid_minutes, overtime_minutes, pay (as Decimal in cents, using fractions)
        week_data = {}  # week_str -> {"paid": int, "overtime": int, "pay": Decimal}

        for shift in slist:
            start_utc = parse_utc(shift["start"])
            end_utc = parse_utc(shift["end"])
            total_minutes = int((end_utc - start_utc).total_seconds() // 60)

            if total_minutes > break_after:
                paid_count = total_minutes - break_minutes
            else:
                paid_count = total_minutes

            # iterate minute by minute for paid minutes (first paid_count minutes of shift are paid)
            # minute i starts at start_utc + i minutes, for i in 0..paid_count-1
            for i in range(paid_count):
                minute_start_utc = start_utc + timedelta(minutes=i)
                minute_start_site = to_site(minute_start_utc)
                site_date = minute_start_site.date()
                site_time = minute_start_site.time()
                date_str = site_date.strftime("%Y-%m-%d")
                is_holiday = date_str in holidays

                wk_sunday = week_sunday(site_date)
                week_str = wk_sunday.strftime("%Y-%m-%d")

                # night check: 22:00 <= time < 06:00 (next day)
                hour = site_time.hour
                minute = site_time.minute
                is_night = (hour >= 22) or (hour < 6)

                # determine if overtime
                if is_holiday:
                    is_overtime = False
                else:
                    used = week_regular_used.get((emp_id, week_str), 0)
                    if used >= weekly_limit:
                        is_overtime = True
                    else:
                        is_overtime = False
                    week_regular_used[(emp_id, week_str)] = used + 1

                # determine extra percent: max of applicable
                applicable = [0]
                if is_night:
                    applicable.append(night_percent)
                if is_overtime:
                    applicable.append(overtime_percent)
                if is_holiday:
                    applicable.append(holiday_percent)
                extra_percent = max(applicable)

                # pay for this minute
                base = Decimal(rate) / Decimal(60)
                minute_pay = base * (Decimal(100 + extra_percent) / Decimal(100))

                wd = week_data.setdefault(week_str, {"paid": 0, "overtime": 0, "pay": Decimal(0)})
                wd["paid"] += 1
                if is_overtime:
                    wd["overtime"] += 1
                wd["pay"] += minute_pay

        for week_str, wd in week_data.items():
            key = (week_str, emp_id)
            pay_cents = wd["pay"].quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            results[key] = {
                "week": week_str,
                "employee": emp_id,
                "paid_minutes": wd["paid"],
                "overtime_minutes": wd["overtime"],
                "pay": int(pay_cents)
            }

    def sort_key_id(emp_id):
        # digits before letters, shorter before longer prefix
        def char_key(c):
            if c.isdigit():
                return (0, c)
            else:
                return (1, c)
        return [char_key(c) for c in emp_id]

    output = list(results.values())
    output.sort(key=lambda r: (r["week"], sort_key_id(r["employee"])))

    return output
