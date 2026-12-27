from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = data["employees"]
    shifts = data["shifts"]

    off_str = site["utc_offset"]
    sign = 1 if off_str[0] == '+' else -1
    oh, om = off_str[1:].split(':')
    offset_minutes = sign * (int(oh) * 60 + int(om))
    offset_td = timedelta(minutes=offset_minutes)

    holidays = set(site["holidays"])  # strings YYYY-MM-DD

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in employees}

    def parse_dt(s):
        # format YYYY-MM-DDTHH:MMZ
        return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                         int(s[11:13]), int(s[14:16]), tzinfo=timezone.utc)

    def week_sunday(date_obj):
        # date_obj is a date; find Sunday of that week
        # Python weekday(): Monday=0 ... Sunday=6
        wd = date_obj.weekday()  # Mon=0..Sun=6
        days_since_sunday = (wd + 1) % 7
        sunday = date_obj - timedelta(days=days_since_sunday)
        return sunday

    # per employee per week: list of dicts with keys for accumulation
    # we need per-minute processing but grouped; for efficiency since max 100 shifts * up to 1440 min each = up to 144000 minutes total, fine.

    # structure: emp_week_data[(emp, week_date_str)] = {
    #   'paid_minutes': int,
    #   'ordered_minutes': list of (is_holiday, is_night) in time order (only non-holiday count towards limit)
    # }
    # Actually we need: for overtime determination, take paid minutes in order worked (excluding holiday minutes from counting towards limit).
    # So we process non-holiday paid minutes in chronological order per employee per week, assign first weekly_limit as regular, rest overtime.
    # Holiday paid minutes are never overtime regardless of position.

    # We need per employee, across all weeks, process shifts in time order (shifts don't overlap, but need global order per employee since a shift could span weeks - but weeks are the grouping; however the "order in which worked" is just time order within that employee globally, filtered by week).

    # Let's gather all minutes per employee as list of (datetime_site, is_holiday) in order.
    emp_minutes = {e["id"]: [] for e in employees}

    for sh in shifts:
        emp = sh["employee"]
        start_utc = parse_dt(sh["start"])
        end_utc = parse_dt(sh["end"])
        start_site = start_utc + offset_td
        end_site = end_utc + offset_td
        total_minutes = int((end_site - start_site).total_seconds() // 60)
        if total_minutes > break_after:
            paid_count = total_minutes - break_minutes
        else:
            paid_count = total_minutes
        # paid minutes are the first paid_count minutes of the shift (break is last break_minutes minutes)
        for i in range(paid_count):
            minute_start = start_site + timedelta(minutes=i)
            date_str = minute_start.strftime("%Y-%m-%d")
            is_holiday = date_str in holidays
            emp_minutes[emp].append((minute_start, is_holiday))

    results = []

    for emp_id, minutes_list in emp_minutes.items():
        if not minutes_list:
            continue
        rate = rates[emp_id]
        # sort by time (shifts don't overlap for same employee, so this gives correct global order)
        minutes_list.sort(key=lambda x: x[0])

        # group by week
        week_groups = {}
        for minute_start, is_holiday in minutes_list:
            d = minute_start.date()
            sunday = week_sunday(d)
            week_str = sunday.strftime("%Y-%m-%d")
            week_groups.setdefault(week_str, []).append((minute_start, is_holiday))

        for week_str, mlist in week_groups.items():
            # mlist already in time order since minutes_list was sorted and we preserved order
            # determine overtime: count non-holiday paid minutes in order, first weekly_limit regular
            non_holiday_count = 0
            paid_minutes_total = 0
            overtime_minutes_total = 0
            total_pay = Decimal(0)
            per_minute_rate = Decimal(rate) / Decimal(60)

            for minute_start, is_holiday in mlist:
                paid_minutes_total += 1
                is_overtime = False
                if not is_holiday:
                    if non_holiday_count >= weekly_limit:
                        is_overtime = True
                        overtime_minutes_total += 1
                    non_holiday_count += 1
                # else: holiday minute, never overtime, doesn't consume weekly_limit

                # determine night
                hour = minute_start.hour
                minute = minute_start.minute
                # night: 22:00 to 06:00 (minute starting at 22:00 inclusive, up to but not including 06:00)
                is_night = (hour >= 22) or (hour < 6)

                # determine applicable percentages
                candidates = []
                if is_night:
                    candidates.append(night_percent)
                if is_overtime:
                    candidates.append(overtime_percent)
                if is_holiday:
                    candidates.append(holiday_percent)

                extra_percent = max(candidates) if candidates else 0

                minute_pay = per_minute_rate * (Decimal(100 + extra_percent) / Decimal(100))
                total_pay += minute_pay

            # round to whole cents, half up
            pay_cents = int(total_pay.quantize(Decimal("1"), rounding=ROUND_HALF_UP))

            results.append({
                "week": week_str,
                "employee": emp_id,
                "paid_minutes": paid_minutes_total,
                "overtime_minutes": overtime_minutes_total,
                "pay": pay_cents
            })

    # sort by week then employee (character by character, digits before letters - this is default string comparison in python since '0'-'9' < 'a'-'z' in ASCII)
    results.sort(key=lambda r: (r["week"], r["employee"]))

    return results
