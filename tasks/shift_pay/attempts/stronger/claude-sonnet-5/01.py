from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = data["employees"]
    shifts = data["shifts"]

    off_str = site["utc_offset"]
    sign = 1 if off_str[0] == '+' else -1
    oh, om = int(off_str[1:3]), int(off_str[4:6])
    offset = timedelta(minutes=sign * (oh * 60 + om))

    holidays = set(site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in employees}

    def parse_dt(s):
        # format YYYY-MM-DDTHH:MMZ
        return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]), int(s[11:13]), int(s[14:16]), tzinfo=timezone.utc)

    # for each employee, collect list of (site_start_minute_absolute, is_holiday, is_night) etc
    # We'll process minute by minute per shift segment but that could be too slow if large; max 100 shifts * 1440 min = 144000, fine.

    # employee -> list of paid minutes info, each minute: (week_start_date, date_str, is_holiday, is_night, absolute_minute_order_key)
    # We need order in which paid minutes were worked (chronological) per week, to determine overtime.

    emp_shifts = {}
    for sh in shifts:
        emp_shifts.setdefault(sh["employee"], []).append(sh)

    def week_start(site_date):
        # site_date is a date object; find Sunday on/before
        # weekday(): Monday=0 ... Sunday=6
        days_since_sunday = (site_date.weekday() + 1) % 7
        return site_date - timedelta(days=days_since_sunday)

    results = []

    for emp_id, sh_list in emp_shifts.items():
        rate = rates[emp_id]
        # sort shifts by start time
        sh_list = sorted(sh_list, key=lambda s: s["start"])

        # for each shift, compute paid minutes (list of minute-start datetimes in site time), excluding break (last break_minutes)
        all_paid_minutes = []  # list of (site_dt_minute_start) in order across all shifts chronologically
        for sh in sh_list:
            start_utc = parse_dt(sh["start"])
            end_utc = parse_dt(sh["end"])
            total_minutes = int((end_utc - start_utc).total_seconds() // 60)
            if total_minutes > break_after:
                paid_count = total_minutes - break_minutes
            else:
                paid_count = total_minutes
            # paid minutes are the first paid_count minutes of the shift
            start_site = start_utc + offset
            for i in range(paid_count):
                minute_dt = start_site + timedelta(minutes=i)
                all_paid_minutes.append(minute_dt)

        # now all_paid_minutes is already in chronological order since shifts sorted and non-overlapping
        # group by week, but overtime determined by order within week, excluding holiday minutes from the count

        # Build per week: list of minutes in order, each with is_holiday, is_night
        week_data = {}  # week_start_date -> list of (is_holiday, is_night)

        for minute_dt in all_paid_minutes:
            site_date = minute_dt.date()
            date_str = site_date.isoformat()
            is_holiday = date_str in holidays
            hour = minute_dt.hour
            is_night = (hour >= 22) or (hour < 6)
            wk = week_start(site_date)
            week_data.setdefault(wk, []).append((is_holiday, is_night))

        for wk, minutes in week_data.items():
            # determine overtime: non-holiday paid minutes counted in order, first weekly_limit regular, rest overtime
            non_holiday_count = 0
            paid_minutes_total = 0
            overtime_minutes_total = 0
            total_pay = Decimal(0)
            rate_dec = Decimal(rate)
            per_minute_base = rate_dec / Decimal(60)

            for is_holiday, is_night in minutes:
                paid_minutes_total += 1
                is_overtime = False
                if not is_holiday:
                    non_holiday_count += 1
                    if non_holiday_count > weekly_limit:
                        is_overtime = True
                        overtime_minutes_total += 1
                # determine highest percent applicable
                pct = 0
                if is_holiday:
                    pct = max(pct, holiday_percent)
                if is_overtime:
                    pct = max(pct, overtime_percent)
                if is_night:
                    pct = max(pct, night_percent)

                minute_pay = per_minute_base * (Decimal(100) + Decimal(pct)) / Decimal(100)
                total_pay += minute_pay

            # round to whole cents, half up
            rounded_pay = total_pay.quantize(Decimal('1'), rounding=ROUND_HALF_UP)

            results.append({
                "week": wk.isoformat(),
                "employee": emp_id,
                "paid_minutes": paid_minutes_total,
                "overtime_minutes": overtime_minutes_total,
                "pay": int(rounded_pay)
            })

    def sort_key(entry):
        emp = entry["employee"]
        char_keys = []
        for c in emp:
            if c.isdigit():
                char_keys.append((0, c))
            else:
                char_keys.append((1, c))
        return (entry["week"], len(emp), char_keys, emp)

    results.sort(key=lambda e: (e["week"], sort_key(e)))

    return results
