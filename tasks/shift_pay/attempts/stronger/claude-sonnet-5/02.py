from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict

def parse_offset(s):
    sign = 1 if s[0] == '+' else -1
    hh, mm = s[1:].split(':')
    return sign * (int(hh) * 60 + int(mm))

def solve(data):
    site = data['site']
    rules = data['rules']
    employees = data['employees']
    shifts = data['shifts']

    offset_minutes = parse_offset(site['utc_offset'])
    holidays = set(site['holidays'])

    break_after = rules['break_after']
    break_minutes = rules['break_minutes']
    weekly_limit = rules['weekly_limit']
    night_percent = rules['night_percent']
    overtime_percent = rules['overtime_percent']
    holiday_percent = rules['holiday_percent']

    rates = {e['id']: e['rate'] for e in employees}

    # For each employee, generate list of (site_datetime_minute_start, is_holiday, is_night) for paid minutes
    # organized by week start (site time), in time order per shift.

    # employee -> week_start_date -> list of (minute_dt_site, is_holiday, is_night) in order
    emp_week_minutes = defaultdict(lambda: defaultdict(list))

    for shift in shifts:
        emp = shift['employee']
        start_str = shift['start']
        end_str = shift['end']

        start_utc = datetime.strptime(start_str, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
        end_utc = datetime.strptime(end_str, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)

        total_minutes = int((end_utc - start_utc).total_seconds() // 60)

        if total_minutes > break_after:
            paid_count = total_minutes - break_minutes
        else:
            paid_count = total_minutes

        # site time start
        site_start = start_utc + timedelta(minutes=offset_minutes)

        # generate paid minutes (first paid_count minutes of the shift, in site time)
        # each minute i (0-indexed) starts at site_start + i minutes
        minutes_list = []
        for i in range(paid_count):
            minute_dt = site_start + timedelta(minutes=i)
            date_str = minute_dt.strftime("%Y-%m-%d")
            is_holiday = date_str in holidays
            hour = minute_dt.hour
            is_night = (hour >= 22) or (hour < 6)
            minutes_list.append((minute_dt, is_holiday, is_night))

        # group by week (Sunday start)
        # need to determine week start for each minute
        for minute_dt, is_holiday, is_night in minutes_list:
            # find the date of Sunday for this minute's date
            d = minute_dt.date()
            # weekday(): Monday=0 ... Sunday=6
            days_since_sunday = (d.weekday() + 1) % 7
            week_start = d - timedelta(days=days_since_sunday)
            week_start_str = week_start.strftime("%Y-%m-%d")
            emp_week_minutes[emp][week_start_str].append((minute_dt, is_holiday, is_night))

    results = []

    for emp_id, weeks in emp_week_minutes.items():
        rate = rates[emp_id]
        for week_str, minute_list in weeks.items():
            # minute_list needs to be in chronological order - but we appended per shift,
            # shifts may not be in order. Sort by minute_dt.
            minute_list.sort(key=lambda x: x[0])

            paid_minutes_count = len(minute_list)
            overtime_minutes_count = 0

            # count non-holiday minutes in order; first weekly_limit are regular, rest overtime
            non_holiday_count = 0
            total_pay = Decimal(0)
            rate_per_minute = Decimal(rate) / Decimal(60)

            for minute_dt, is_holiday, is_night in minute_list:
                is_overtime = False
                if not is_holiday:
                    non_holiday_count += 1
                    if non_holiday_count > weekly_limit:
                        is_overtime = True
                        overtime_minutes_count += 1

                # determine percent extras
                percents = []
                if is_night:
                    percents.append(night_percent)
                if is_overtime:
                    percents.append(overtime_percent)
                if is_holiday:
                    percents.append(holiday_percent)

                max_percent = max(percents) if percents else 0

                minute_pay = rate_per_minute * (Decimal(100 + max_percent) / Decimal(100))
                total_pay += minute_pay

            # round to whole cents, half up
            pay_rounded = total_pay.quantize(Decimal('1'), rounding=ROUND_HALF_UP)

            results.append({
                "week": week_str,
                "employee": emp_id,
                "paid_minutes": paid_minutes_count,
                "overtime_minutes": overtime_minutes_count,
                "pay": int(pay_rounded)
            })

    # sort by week, then by employee id (char by char, digits before letters - this is default string comparison)
    results.sort(key=lambda r: (r['week'], r['employee']))

    return results
