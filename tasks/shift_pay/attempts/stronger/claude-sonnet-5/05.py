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
    return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]), int(s[11:13]), int(s[14:16]), tzinfo=timezone.utc)


def week_sunday(d):
    # d is a date; Sunday-based week start
    # Python weekday(): Monday=0 ... Sunday=6
    wd = (d.weekday() + 1) % 7  # Sunday=0
    return d - timedelta(days=wd)


def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = data["employees"]
    shifts = data["shifts"]

    offset_min = parse_offset(site["utc_offset"])
    holidays = set(site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]

    rate_map = {e["id"]: e["rate"] for e in employees}

    # For each employee, collect paid minute-intervals (as list of site-local minute start datetimes)
    # We'll process minute by minute using intervals, but shifts up to 24h and 100 shifts -> fine minute-by-minute per shift.

    emp_shifts = defaultdict(list)
    for sh in shifts:
        emp_shifts[sh["employee"]].append(sh)

    # results: dict (week_date_str, employee) -> accumulate
    results = {}

    offset_delta = timedelta(minutes=offset_min)

    for emp_id, slist in emp_shifts.items():
        rate = rate_map[emp_id]
        # sort shifts by start time
        slist_sorted = sorted(slist, key=lambda s: parse_dt(s["start"]))

        # Build list of paid minutes, each as a site-local datetime (minute start), in order of work
        paid_minute_list = []  # list of datetime (site local) representing minute start

        for sh in slist_sorted:
            start_utc = parse_dt(sh["start"])
            end_utc = parse_dt(sh["end"])
            total_minutes = int((end_utc - start_utc).total_seconds() // 60)

            if total_minutes > break_after:
                paid_count = total_minutes - break_minutes
            else:
                paid_count = total_minutes

            # paid minutes are the first paid_count minutes of the shift (break is last break_minutes minutes)
            start_site = start_utc + offset_delta
            for i in range(paid_count):
                minute_start = start_site + timedelta(minutes=i)
                paid_minute_list.append(minute_start)

        # Now paid_minute_list is already in chronological order (shifts sorted, non-overlapping)
        # Group by week (site local date of the minute)
        # Need to determine holiday status, night status, and weekly ordering for overtime (excluding holiday minutes from count)

        # First, group indices by week
        week_groups = defaultdict(list)  # week_sunday_date -> list of minute datetimes in order
        for m in paid_minute_list:
            d = m.date()
            wk = week_sunday(d)
            week_groups[wk].append(m)

        for wk, minutes_list in week_groups.items():
            # minutes_list is in chronological order already (since paid_minute_list was chronological)
            # determine overtime: count non-holiday minutes, first weekly_limit are regular, rest overtime
            non_holiday_count = 0
            total_paid = 0
            overtime_count = 0
            total_pay = Decimal(0)

            per_minute_cents = Decimal(rate) / Decimal(60)

            for m in minutes_list:
                d_str = m.strftime("%Y-%m-%d")
                is_holiday = d_str in holidays

                is_overtime = False
                if not is_holiday:
                    non_holiday_count += 1
                    if non_holiday_count > weekly_limit:
                        is_overtime = True
                        overtime_count += 1

                # night check: minute starts at m.time(), night from 22:00 to 06:00
                hour = m.hour
                is_night = (hour >= 22) or (hour < 6)

                # determine highest percent among applicable
                pct = 0
                if is_night:
                    pct = max(pct, night_percent)
                if is_overtime:
                    pct = max(pct, overtime_percent)
                if is_holiday:
                    pct = max(pct, holiday_percent)

                minute_pay = per_minute_cents * (Decimal(100) + Decimal(pct)) / Decimal(100)
                total_pay += minute_pay
                total_paid += 1

            # round total_pay to whole cents, half up
            rounded = total_pay.quantize(Decimal('1'), rounding=ROUND_HALF_UP)

            key = (wk.strftime("%Y-%m-%d"), emp_id)
            results[key] = {
                "week": wk.strftime("%Y-%m-%d"),
                "employee": emp_id,
                "paid_minutes": total_paid,
                "overtime_minutes": overtime_count,
                "pay": int(rounded)
            }

    # sort output
    def sort_key(item):
        week_str, emp_id = item
        # custom compare for employee id: digits before letters, shorter prefix first
        # We can achieve desired ordering by comparing tuples of (char_rank, char) for each position
        def rank(c):
            if c.isdigit():
                return (0, c)
            else:
                return (1, c)
        emp_key = tuple(rank(c) for c in emp_id)
        return (week_str, emp_key)

    sorted_keys = sorted(results.keys(), key=sort_key)
    output = [results[k] for k in sorted_keys]
    return output
