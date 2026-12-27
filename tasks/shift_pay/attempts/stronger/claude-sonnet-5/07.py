from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict


def parse_offset(s):
    sign = 1 if s[0] == '+' else -1
    hh, mm = s[1:].split(':')
    return sign * (int(hh) * 60 + int(mm))


def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = data["employees"]
    shifts = data["shifts"]

    offset_minutes = parse_offset(site["utc_offset"])
    holidays = set(site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in employees}

    # per employee, per week-sunday: list of (minute_start_site_time_dt, is_holiday) in order worked
    # we need: for each employee, sequence of paid minutes across all shifts in order of start time,
    # grouped by week, to determine overtime based on order worked within that week (excluding holiday minutes from count)

    # First, gather all paid minutes per employee as list of (utc_start_minute_dt, site_dt) tuples, sorted by start time (shift start)
    # But order "in which they were worked" - within a shift minutes are in order; shifts don't overlap so overall order by time works.

    emp_shifts = defaultdict(list)
    for sh in shifts:
        emp_shifts[sh["employee"]].append(sh)

    results = []

    for emp_id, rate in rates.items():
        shift_list = sorted(emp_shifts.get(emp_id, []), key=lambda s: s["start"])

        # Build list of paid minutes, each as a site-time datetime (start of minute), across all shifts in order
        paid_minutes_list = []  # list of datetime in site time (naive, representing site time)

        for sh in shift_list:
            start = datetime.strptime(sh["start"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
            end = datetime.strptime(sh["end"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
            total_minutes = int((end - start).total_seconds() // 60)

            if total_minutes > break_after:
                paid_count = total_minutes - break_minutes
            else:
                paid_count = total_minutes

            # paid minutes are the first paid_count minutes of the shift (break is last break_minutes minutes)
            site_start = start + timedelta(minutes=offset_minutes)

            for i in range(paid_count):
                minute_dt = site_start + timedelta(minutes=i)
                paid_minutes_list.append(minute_dt)

        # Now group by week (Sunday) in order worked, track holiday status per minute
        # paid_minutes_list is already in order since shifts sorted by start and non-overlapping

        # For each week, we need minutes in order worked (overall order across employee's work)
        # but overtime computed per week using only non-holiday minutes count against weekly_limit

        # First, determine week for each minute
        def week_sunday(dt):
            # dt is site time naive
            # weekday(): Monday=0 ... Sunday=6
            days_since_sunday = (dt.weekday() + 1) % 7
            sunday_date = dt.date() - timedelta(days=days_since_sunday)
            return sunday_date

        # Group minutes by week, preserving order
        week_minutes = defaultdict(list)  # week_sunday -> list of (dt, is_holiday)
        for dt in paid_minutes_list:
            wk = week_sunday(dt)
            date_str = dt.date().isoformat()
            is_holiday = date_str in holidays
            week_minutes[wk].append((dt, is_holiday))

        for wk, minutes in week_minutes.items():
            # minutes already in order (since paid_minutes_list was in order and we just filtered)
            # compute overtime: count non-holiday minutes in order, first weekly_limit are regular
            non_holiday_count = 0
            total_paid = len(minutes)
            overtime_count = 0

            total_pay = Decimal(0)
            rate_dec = Decimal(rate)  # cents per hour
            per_minute = rate_dec / Decimal(60)

            for dt, is_holiday in minutes:
                is_overtime = False
                if not is_holiday:
                    non_holiday_count += 1
                    if non_holiday_count > weekly_limit:
                        is_overtime = True
                        overtime_count += 1

                # night check: minute dt, hour
                hour = dt.hour
                is_night = (hour >= 22) or (hour < 6)

                # determine applicable percentages
                applicable = []
                if is_night:
                    applicable.append(night_percent)
                if is_overtime:
                    applicable.append(overtime_percent)
                if is_holiday:
                    applicable.append(holiday_percent)

                pct = max(applicable) if applicable else 0

                minute_pay = per_minute * (Decimal(100) + Decimal(pct)) / Decimal(100)
                total_pay += minute_pay

            # round to whole cents, half up
            rounded_pay = total_pay.quantize(Decimal('1'), rounding=ROUND_HALF_UP)

            results.append({
                "week": wk.isoformat(),
                "employee": emp_id,
                "paid_minutes": total_paid,
                "overtime_minutes": overtime_count,
                "pay": int(rounded_pay)
            })

    # sort by week, then employee (char by char, digits before letters - this is just standard string comparison since digits < letters in ASCII)
    results.sort(key=lambda r: (r["week"], r["employee"]))

    return results
