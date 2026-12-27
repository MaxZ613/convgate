def solve(data):
    from datetime import datetime, timedelta
    from collections import defaultdict

    site = data["site"]
    utc_offset_str = site["utc_offset"]
    sign = 1 if utc_offset_str[0] == '+' else -1
    oh, om = int(utc_offset_str[1:3]), int(utc_offset_str[4:6])
    utc_offset_minutes = sign * (oh * 60 + om)

    holidays = set(site["holidays"])

    rules = data["rules"]
    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]

    employees = {e["id"]: e["rate"] for e in data["employees"]}

    def parse_dt(s):
        return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                        int(s[11:13]), int(s[14:16]))

    def get_week_sunday(d):
        days_since_sunday = (d.weekday() + 1) % 7
        return d - timedelta(days=days_since_sunday)

    def is_night(h):
        return h >= 22 or h < 6

    # emp_week_data[emp_id][week_str] = list of (site_minute datetime, on_holiday, is_night)
    emp_week_data = defaultdict(lambda: defaultdict(list))

    for shift in data["shifts"]:
        emp_id = shift["employee"]
        start_utc = parse_dt(shift["start"])
        end_utc = parse_dt(shift["end"])

        duration = int((end_utc - start_utc).total_seconds() // 60)

        if duration > break_after:
            paid_duration = duration - break_minutes
        else:
            paid_duration = duration

        for i in range(paid_duration):
            utc_minute = start_utc + timedelta(minutes=i)
            site_minute = utc_minute + timedelta(minutes=utc_offset_minutes)

            site_date = site_minute.date()
            date_str = site_date.strftime("%Y-%m-%d")
            on_holiday = date_str in holidays

            week_sunday = get_week_sunday(site_date)
            week_str = week_sunday.strftime("%Y-%m-%d")

            night = is_night(site_minute.hour)

            emp_week_data[emp_id][week_str].append(
                (site_minute, on_holiday, night)
            )

    results = []

    for emp_id, week_dict in emp_week_data.items():
        rate = employees[emp_id]

        for week_str, minutes in week_dict.items():
            minutes.sort(key=lambda x: x[0])

            regular_count = 0
            paid_minutes_count = len(minutes)
            overtime_minutes_count = 0
            pay_sum = 0  # sum of (100 + extra_percent)

            for (site_minute, on_holiday, night) in minutes:
                if on_holiday:
                    is_overtime = False
                else:
                    is_overtime = regular_count >= weekly_limit
                    regular_count += 1
                    if is_overtime:
                        overtime_minutes_count += 1

                percents = []
                if night:
                    percents.append(night_percent)
                if is_overtime:
                    percents.append(overtime_percent)
                if on_holiday:
                    percents.append(holiday_percent)

                extra = max(percents) if percents else 0
                pay_sum += 100 + extra

            # total pay = rate * pay_sum / 6000, rounded half-up
            numerator = rate * pay_sum
            denominator = 6000
            # half-up rounding: (2*numerator + denominator) // (2*denominator)
            pay_cents = (2 * numerator + denominator) // (2 * denominator)

            results.append({
                "week": week_str,
                "employee": emp_id,
                "paid_minutes": paid_minutes_count,
                "overtime_minutes": overtime_minutes_count,
                "pay": pay_cents
            })

    def emp_sort_key(eid):
        return [ord(c) if c.isdigit() else ord(c) + 100 for c in eid]

    results.sort(key=lambda x: (x["week"], emp_sort_key(x["employee"])))

    return results
