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

    def parse_dt(s):
        return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                        int(s[11:13]), int(s[14:16]))

    def to_site(utc_dt):
        return utc_dt + timedelta(minutes=offset_minutes)

    def get_week_sunday(site_dt):
        d = site_dt.date()
        days_since_sunday = (d.weekday() + 1) % 7
        return d - timedelta(days=days_since_sunday)

    def is_night(site_dt):
        h = site_dt.hour
        return h >= 22 or h < 6

    results = {}

    for emp in employees_list:
        eid = emp["id"]
        rate = emp["rate"]

        emp_shifts = [s for s in shifts if s["employee"] == eid]

        all_paid = []  # list of (site_dt, is_holiday)

        for shift in emp_shifts:
            start_utc = parse_dt(shift["start"])
            end_utc = parse_dt(shift["end"])
            duration = int((end_utc - start_utc).total_seconds() // 60)

            if duration > break_after:
                paid_duration = duration - break_minutes
            else:
                paid_duration = duration

            for i in range(paid_duration):
                utc_min = start_utc + timedelta(minutes=i)
                site_min = to_site(utc_min)
                date_str = site_min.date().isoformat()
                is_hol = date_str in holidays
                all_paid.append((site_min, is_hol))

        all_paid.sort(key=lambda x: x[0])

        week_minutes = defaultdict(list)
        for (site_dt, is_hol) in all_paid:
            week = get_week_sunday(site_dt)
            week_minutes[week].append((site_dt, is_hol))

        for week, minutes in week_minutes.items():
            paid_count = len(minutes)
            ot_minutes = 0
            regular_count = 0
            pay_numerator = 0  # pay = pay_numerator / (100 * 60) cents

            for (site_dt, is_hol) in minutes:
                night = is_night(site_dt)

                is_ot = False
                if not is_hol:
                    if regular_count < weekly_limit:
                        regular_count += 1
                    else:
                        is_ot = True
                        ot_minutes += 1

                percs = []
                if night:
                    percs.append(night_percent)
                if is_ot:
                    percs.append(overtime_percent)
                if is_hol:
                    percs.append(holiday_percent)

                if percs:
                    extra_pct = max(percs)
                    pay_numerator += rate * (100 + extra_pct)
                else:
                    pay_numerator += rate * 100

            # Round half-up: pay_numerator / (100 * 60)
            den = 100 * 60
            pay_cents = (pay_numerator * 2 + den) // (2 * den)

            week_str = week.isoformat()
            results[(week_str, eid)] = {
                "week": week_str,
                "employee": eid,
                "paid_minutes": paid_count,
                "overtime_minutes": ot_minutes,
                "pay": pay_cents
            }

    def emp_sort_key(eid):
        return tuple(
            ord(c) - ord('0') if c.isdigit() else ord(c) - ord('a') + 10
            for c in eid
        )

    sorted_results = sorted(
        results.values(),
        key=lambda x: (x["week"], emp_sort_key(x["employee"]))
    )

    return sorted_results
