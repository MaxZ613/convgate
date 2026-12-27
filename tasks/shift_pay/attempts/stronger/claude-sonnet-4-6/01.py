def solve(data):
    from fractions import Fraction
    from datetime import date, timedelta
    from collections import defaultdict

    utc_offset_str = data["site"]["utc_offset"]
    sign = 1 if utc_offset_str[0] == '+' else -1
    oh, om = int(utc_offset_str[1:3]), int(utc_offset_str[4:6])
    offset_minutes = sign * (oh * 60 + om)

    holidays = set(data["site"]["holidays"])
    rules = data["rules"]
    break_after = rules["break_after"]
    break_minutes_val = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]

    employees = {e["id"]: e["rate"] for e in data["employees"]}

    REF = date(2000, 1, 1)

    def parse_utc_minute(s):
        y, mo, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
        h, mi = int(s[11:13]), int(s[14:16])
        days = (date(y, mo, d) - REF).days
        return days * 24 * 60 + h * 60 + mi

    def site_minute_info(site_m):
        # Returns (date_str, week_str, is_night)
        total_mins = site_m
        days = total_mins // (24 * 60)
        mins = total_mins % (24 * 60)
        if mins < 0:
            mins += 24 * 60
            days -= 1
        d = REF + timedelta(days=days)
        date_str = d.isoformat()
        # Week: Sunday-based
        days_since_sunday = (d.weekday() + 1) % 7
        sunday = d - timedelta(days=days_since_sunday)
        week_str = sunday.isoformat()
        is_night = mins >= 22 * 60 or mins < 6 * 60
        return date_str, week_str, is_night

    results = {}

    for emp_id, rate in employees.items():
        shifts = [s for s in data["shifts"] if s["employee"] == emp_id]

        all_paid = []

        for shift in shifts:
            start_utc = parse_utc_minute(shift["start"])
            end_utc = parse_utc_minute(shift["end"])
            duration = end_utc - start_utc

            if duration > break_after:
                paid_end_utc = end_utc - break_minutes_val
            else:
                paid_end_utc = end_utc

            for utc_m in range(start_utc, paid_end_utc):
                site_m = utc_m + offset_minutes
                date_str, week_str, is_night = site_minute_info(site_m)
                is_holiday = date_str in holidays
                all_paid.append((utc_m, week_str, is_holiday, is_night))

        all_paid.sort(key=lambda x: x[0])

        week_minutes = defaultdict(list)
        for item in all_paid:
            week_minutes[item[1]].append(item)

        for week, minutes in week_minutes.items():
            regular_count = 0
            week_data = []
            for item in minutes:
                utc_m, week_str, is_holiday, is_night = item
                if is_holiday:
                    is_overtime = False
                else:
                    if regular_count < weekly_limit:
                        regular_count += 1
                        is_overtime = False
                    else:
                        is_overtime = True
                week_data.append((is_holiday, is_night, is_overtime))

            paid_minutes = len(week_data)
            overtime_minutes = sum(1 for x in week_data if x[2])

            total_pay = Fraction(0)
            rate_f = Fraction(rate, 60)

            for is_holiday, is_night, is_overtime in week_data:
                pcts = []
                if is_night:
                    pcts.append(night_percent)
                if is_overtime:
                    pcts.append(overtime_percent)
                if is_holiday:
                    pcts.append(holiday_percent)

                if pcts:
                    max_pct = max(pcts)
                    pay_m = rate_f * Fraction(100 + max_pct, 100)
                else:
                    pay_m = rate_f

                total_pay += pay_m

            rounded = int(total_pay + Fraction(1, 2))

            results[(week, emp_id)] = {
                "week": week,
                "employee": emp_id,
                "paid_minutes": paid_minutes,
                "overtime_minutes": overtime_minutes,
                "pay": rounded
            }

    sorted_results = sorted(results.values(), key=lambda x: (x["week"], x["employee"]))

    return sorted_results
