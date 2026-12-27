def solve(data):
    from datetime import datetime, timedelta
    from collections import defaultdict

    site = data["site"]
    rules = data["rules"]
    employees = data["employees"]
    shifts = data["shifts"]

    utc_offset_str = site["utc_offset"]
    sign = 1 if utc_offset_str[0] == '+' else -1
    oh, om = int(utc_offset_str[1:3]), int(utc_offset_str[4:6])
    utc_offset_minutes = sign * (oh * 60 + om)

    holidays = set(site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]

    emp_rate = {e["id"]: e["rate"] for e in employees}

    def parse_utc(s):
        return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                        int(s[11:13]), int(s[14:16]))

    def to_site_time(utc_dt):
        return utc_dt + timedelta(minutes=utc_offset_minutes)

    def get_week_sunday(d):
        days_since_sunday = (d.weekday() + 1) % 7
        sunday = d - timedelta(days=days_since_sunday)
        return sunday

    def is_night(minute_site_time):
        hour = minute_site_time.hour
        return hour >= 22 or hour < 6

    results = {}

    for emp in employees:
        eid = emp["id"]
        rate = emp["rate"]

        emp_shifts = [s for s in shifts if s["employee"] == eid]

        paid_minutes_list = []

        for shift in emp_shifts:
            start_utc = parse_utc(shift["start"])
            end_utc = parse_utc(shift["end"])
            duration = int((end_utc - start_utc).total_seconds() // 60)

            if duration > break_after:
                break_start_offset = duration - break_minutes
            else:
                break_start_offset = duration  # no break minutes

            for i in range(duration):
                if duration > break_after and i >= break_start_offset:
                    continue  # break minute, skip
                minute_utc = start_utc + timedelta(minutes=i)
                minute_site = to_site_time(minute_utc)
                d = minute_site.date()
                date_str = d.isoformat()
                is_holiday = date_str in holidays
                night = is_night(minute_site)
                paid_minutes_list.append((minute_site, is_holiday, night))

        paid_minutes_list.sort(key=lambda x: x[0])

        week_minutes = defaultdict(list)
        for item in paid_minutes_list:
            site_dt, is_hol, is_ngt = item
            sunday = get_week_sunday(site_dt.date())
            week_key = sunday.isoformat()
            week_minutes[week_key].append(item)

        for week_key, minutes in week_minutes.items():
            regular_count = 0
            paid_count = 0
            overtime_count = 0
            pay_numerator = 0

            for (site_dt, is_hol, is_ngt) in minutes:
                paid_count += 1

                is_overtime = False
                if not is_hol:
                    if regular_count < weekly_limit:
                        regular_count += 1
                    else:
                        is_overtime = True
                        overtime_count += 1

                applicable = []
                if is_ngt:
                    applicable.append(night_percent)
                if is_overtime:
                    applicable.append(overtime_percent)
                if is_hol:
                    applicable.append(holiday_percent)

                extra = max(applicable) if applicable else 0
                pay_numerator += rate * (100 + extra)

            denom = 60 * 100
            pay_floor = pay_numerator // denom
            remainder = pay_numerator % denom
            if remainder * 2 >= denom:
                pay_cents = pay_floor + 1
            else:
                pay_cents = pay_floor

            key = (week_key, eid)
            results[key] = {
                "week": week_key,
                "employee": eid,
                "paid_minutes": paid_count,
                "overtime_minutes": overtime_count,
                "pay": pay_cents
            }

    def sort_key(item):
        week, eid = item[0]
        return (week, eid)

    sorted_results = sorted(results.items(), key=sort_key)
    return [v for k, v in sorted_results]
