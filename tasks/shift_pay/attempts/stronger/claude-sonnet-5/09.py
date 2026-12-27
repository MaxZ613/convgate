from datetime import datetime, timedelta, timezone

def solve(data):
    site = data["site"]
    rules = data["rules"]
    employees = data["employees"]
    shifts = data["shifts"]

    # parse utc offset
    off_str = site["utc_offset"]
    sign = 1 if off_str[0] == '+' else -1
    oh, om = off_str[1:].split(":")
    offset_minutes = sign * (int(oh) * 60 + int(om))
    offset = timedelta(minutes=offset_minutes)

    holidays = set(site["holidays"])  # strings YYYY-MM-DD

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_percent = rules["night_percent"]
    overtime_percent = rules["overtime_percent"]
    holiday_percent = rules["holiday_percent"]

    rate_map = {e["id"]: e["rate"] for e in employees}

    def parse_dt(s):
        # format YYYY-MM-DDTHH:MMZ
        return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                         int(s[11:13]), int(s[14:16]), tzinfo=timezone.utc)

    # for each employee, collect paid minutes with their site-local datetime (minute start)
    # minute represented as site-local datetime (naive, since offset is fixed)
    emp_minutes = {e["id"]: [] for e in employees}

    for sh in shifts:
        emp = sh["employee"]
        start = parse_dt(sh["start"])
        end = parse_dt(sh["end"])
        total_minutes = int((end - start).total_seconds() // 60)
        # determine break
        if total_minutes > break_after:
            paid_count = total_minutes - break_minutes
        else:
            paid_count = total_minutes
        # paid minutes are first paid_count minutes of the shift (break is last break_minutes)
        # generate site-local datetimes for minutes 0..paid_count-1
        site_start = start + offset
        for i in range(paid_count):
            minute_dt = site_start + timedelta(minutes=i)
            emp_minutes[emp].append(minute_dt)

    def week_sunday(d):
        # d is a date object; find the Sunday <= d
        # weekday(): Monday=0 ... Sunday=6
        days_since_sunday = (d.weekday() + 1) % 7
        return d - timedelta(days=days_since_sunday)

    results = []

    for emp_id, minutes in emp_minutes.items():
        if not minutes:
            continue
        minutes.sort()
        rate = rate_map[emp_id]

        # group by week
        # first determine week for each minute
        # week keyed by sunday date string
        week_groups = {}  # week_sunday_date -> list of minute_dt in order
        for m in minutes:
            d = m.date()
            sunday = week_sunday(d)
            week_groups.setdefault(sunday, []).append(m)

        for sunday, mlist in week_groups.items():
            mlist.sort()
            # count non-holiday paid minutes in order to determine overtime
            # need to track cumulative count of non-holiday paid minutes
            non_holiday_count = 0
            total_paid = 0
            overtime_count = 0
            total_pay_cents = 0  # will accumulate exact fractions using Fraction-like via integer scaling

            # use exact arithmetic: pay per minute = rate/60 * (1+percent/100)
            # accumulate as fraction with denominator 60*100 = 6000
            # total in units of rate * (100+percent) / 6000  -> sum numerators, then final = sum * rate / 6000 (approx)
            # let's accumulate sum_percent_factor = sum over minutes of (100 + percent)
            # pay_cents_exact = rate * sum_percent_factor / 6000
            sum_factor = 0

            for m in mlist:
                date_str = m.strftime("%Y-%m-%d")
                is_holiday = date_str in holidays
                hour = m.hour
                is_night = (hour >= 22) or (hour < 6)

                if is_holiday:
                    is_overtime = False
                else:
                    if non_holiday_count < weekly_limit:
                        is_overtime = False
                    else:
                        is_overtime = True
                    non_holiday_count += 1

                total_paid += 1
                if is_overtime:
                    overtime_count += 1

                # determine percent: highest applicable among night, overtime, holiday
                candidates = [0]
                if is_night:
                    candidates.append(night_percent)
                if is_overtime:
                    candidates.append(overtime_percent)
                if is_holiday:
                    candidates.append(holiday_percent)
                percent = max(candidates)

                sum_factor += (100 + percent)

            # exact pay in cents = rate * sum_factor / 6000
            # rate in cents per hour, sum_factor dimensionless *100 scale
            numerator = rate * sum_factor
            denominator = 6000
            # round half up
            # compute numerator/denominator rounded to nearest integer, half rounds up
            q, r = divmod(numerator, denominator)
            if 2 * r >= denominator:
                q += 1
            pay = q

            results.append({
                "week": sunday.strftime("%Y-%m-%d"),
                "employee": emp_id,
                "paid_minutes": total_paid,
                "overtime_minutes": overtime_count,
                "pay": pay
            })

    def sort_key(item):
        return (item["week"], item["employee"])

    results.sort(key=sort_key)

    return results
