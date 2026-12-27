from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict


def parse_offset(s):
    sign = 1 if s[0] == '+' else -1
    hh = int(s[1:3])
    mm = int(s[4:6])
    return sign * (hh * 60 + mm)


def parse_dt(s):
    # YYYY-MM-DDTHH:MMZ
    return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                     int(s[11:13]), int(s[14:16]), tzinfo=timezone.utc)


def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = data["employees"]
    shifts = data["shifts"]

    offset_min = parse_offset(site["utc_offset"])
    offset_delta = timedelta(minutes=offset_min)
    holidays = set(site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in employees}

    # For each employee: list of (site_minute_start_datetime, is_holiday, is_night) for each paid minute
    # We'll process shift by shift, generate paid minutes with their site-time minute start.
    # Each paid minute: site_dt (datetime, naive, representing site local time of the minute start)
    # We need to order minutes per employee by work order (start time), not by site day boundaries necessarily,
    # but shifts don't overlap for same employee, so sorting by actual UTC start order is same as site time order
    # since offset is constant.

    emp_minutes = defaultdict(list)  # employee -> list of (utc_minute_start, site_dt)

    for sh in shifts:
        emp = sh["employee"]
        start = parse_dt(sh["start"])
        end = parse_dt(sh["end"])
        total_minutes = int((end - start).total_seconds() // 60)
        if total_minutes > break_after:
            paid_count = total_minutes - break_minutes
        else:
            paid_count = total_minutes

        # paid minutes are the first paid_count minutes (break is last break_minutes minutes)
        for i in range(paid_count):
            minute_start_utc = start + timedelta(minutes=i)
            site_dt = minute_start_utc + offset_delta
            emp_minutes[emp].append((minute_start_utc, site_dt))

    # Now group by employee, week, and compute things
    # week: Sunday 00:00 site time that the minute's site_dt falls into
    # need ordering: paid minutes in order worked (by start time) per employee, per week counted separately
    # but order across weeks doesn't matter since weekly_limit resets per week based on order within that week only
    
    # First, for each employee, sort minutes by utc_minute_start (chronological order, same as site time order since offset constant)
    
    results = []

    for emp_id, minutes in emp_minutes.items():
        minutes.sort(key=lambda x: x[0])
        rate = rates[emp_id]
        rate_per_minute = Decimal(rate) / Decimal(60)  # cents per minute

        # group minutes by week (site time), maintaining order
        week_minutes = defaultdict(list)  # week_sunday_date_str -> list of (site_dt,)
        for utc_start, site_dt in minutes:
            # compute week sunday
            d = site_dt.date()
            # weekday: Monday=0 ... Sunday=6 in python's weekday(); we want Sunday start
            # days since last Sunday: if weekday() == 6 (Sunday), 0 days back
            wd = d.weekday()  # Mon=0..Sun=6
            days_back = (wd + 1) % 7
            sunday = d - timedelta(days=days_back)
            week_key = sunday.isoformat()
            week_minutes[week_key].append(site_dt)

        for week_key, site_dts in week_minutes.items():
            # site_dts already in chronological order due to minutes sorted
            paid_minutes_count = len(site_dts)
            overtime_count = 0
            total_pay = Decimal(0)
            non_holiday_counter = 0  # count of non-holiday paid minutes seen so far in this week, in order

            for site_dt in site_dts:
                date_str = site_dt.date().isoformat()
                is_holiday = date_str in holidays
                hour = site_dt.hour
                is_night = (hour >= 22) or (hour < 6)

                is_overtime = False
                if not is_holiday:
                    non_holiday_counter += 1
                    if non_holiday_counter > weekly_limit:
                        is_overtime = True
                        overtime_count += 1

                # determine applicable percent: max of applicable
                percents = []
                if is_night:
                    percents.append(night_percent)
                if is_overtime:
                    percents.append(overtime_percent)
                if is_holiday:
                    percents.append(holiday_percent)

                extra_percent = max(percents) if percents else 0

                minute_pay = rate_per_minute * (Decimal(100) + Decimal(extra_percent)) / Decimal(100)
                total_pay += minute_pay

            # round to whole cents, half up
            rounded_pay = total_pay.quantize(Decimal('1'), rounding=ROUND_HALF_UP)

            results.append({
                "week": week_key,
                "employee": emp_id,
                "paid_minutes": paid_minutes_count,
                "overtime_minutes": overtime_count,
                "pay": int(rounded_pay)
            })

    # sort by week, then by employee (character by character, digits before letters - this is default string comparison)
    results.sort(key=lambda r: (r["week"], r["employee"]))

    return results
