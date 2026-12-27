def solve(data):
    from datetime import datetime, timedelta, date
    from collections import defaultdict

    site = data["site"]
    rules = data["rules"]
    employees_list = data["employees"]
    shifts = data["shifts"]

    # Parse UTC offset
    utc_offset_str = site["utc_offset"]
    sign = 1 if utc_offset_str[0] == '+' else -1
    oh, om = int(utc_offset_str[1:3]), int(utc_offset_str[4:6])
    offset_minutes = sign * (oh * 60 + om)

    holidays = set(site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]

    emp_rate = {e["id"]: e["rate"] for e in employees_list}

    def parse_dt(s):
        return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                        int(s[11:13]), int(s[14:16]))

    def get_week_sunday(site_dt):
        d = site_dt.date()
        days_since_sunday = (d.weekday() + 1) % 7
        return d - timedelta(days=days_since_sunday)

    def is_night(site_dt):
        h = site_dt.hour
        return h >= 22 or h < 6

    emp_shifts = defaultdict(list)
    for shift in shifts:
        emp_shifts[shift["employee"]].append(shift)

    # (emp_id, week_str) -> list of (utc_dt, is_holiday, is_night_flag)
    emp_week_minutes = defaultdict(list)

    for emp in employees_list:
        eid = emp["id"]

        for shift in sorted(emp_shifts[eid], key=lambda s: s["start"]):
            start_utc = parse_dt(shift["start"])
            end_utc = parse_dt(shift["end"])

            duration = int((end_utc - start_utc).total_seconds() // 60)

            if duration > break_after:
                paid_end_utc = end_utc - timedelta(minutes=break_minutes)
            else:
                paid_end_utc = end_utc

            current_utc = start_utc
            while current_utc < paid_end_utc:
                site_dt = current_utc + timedelta(minutes=offset_minutes)
                d_str = site_dt.date().isoformat()
                week_str = get_week_sunday(site_dt).isoformat()

                is_hol = d_str in holidays
                is_nit = is_night(site_dt)

                emp_week_minutes[(eid, week_str)].append((current_utc, is_hol, is_nit))
                current_utc += timedelta(minutes=1)

    output = []

    for (eid, week_str), minutes_list in emp_week_minutes.items():
        minutes_list.sort(key=lambda x: x[0])

        rate = emp_rate[eid]
        regular_count = 0
        paid_minutes = len(minutes_list)
        overtime_minutes = 0
        pay_numerator = 0

        for (utc_dt, is_hol, is_nit) in minutes_list:
            is_overtime = False

            if not is_hol:
                if regular_count < weekly_limit:
                    regular_count += 1
                else:
                    is_overtime = True
                    overtime_minutes += 1

            extras = []
            if is_nit:
                extras.append(night_percent)
            if is_overtime:
                extras.append(overtime_percent)
            if is_hol:
                extras.append(holiday_percent)

            extra_pct = max(extras) if extras else 0
            pay_numerator += (100 + extra_pct)

        # pay = rate * pay_numerator / 6000, rounded half-up
        pay_exact_num = rate * pay_numerator
        pay_exact_den = 6000
        pay = (2 * pay_exact_num + pay_exact_den) // (2 * pay_exact_den)

        output.append({
            "week": week_str,
            "employee": eid,
            "paid_minutes": paid_minutes,
            "overtime_minutes": overtime_minutes,
            "pay": pay
        })

    output.sort(key=lambda x: (x["week"], x["employee"]))

    return output
