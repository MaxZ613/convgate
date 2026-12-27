from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP


def parse_offset(s):
    sign = 1 if s[0] == '+' else -1
    hh, mm = s[1:].split(':')
    return sign * (int(hh) * 60 + int(mm))


def parse_dt(s):
    # YYYY-MM-DDTHH:MMZ
    return datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                     int(s[11:13]), int(s[14:16]), tzinfo=timezone.utc)


def solve(data):
    site = data['site']
    rules = data['rules']
    employees = data['employees']
    shifts = data['shifts']

    offset_minutes = parse_offset(site['utc_offset'])
    offset = timedelta(minutes=offset_minutes)
    holidays = set(site['holidays'])

    break_after = rules['break_after']
    break_minutes = rules['break_minutes']
    weekly_limit = rules['weekly_limit']
    night_percent = rules['night_percent']
    overtime_percent = rules['overtime_percent']
    holiday_percent = rules['holiday_percent']

    rate_by_emp = {e['id']: e['rate'] for e in employees}

    # group shifts by employee
    shifts_by_emp = {e['id']: [] for e in employees}
    for sh in shifts:
        shifts_by_emp[sh['employee']].append(sh)

    def site_time(dt_utc):
        return dt_utc + offset

    def week_start(site_dt):
        # Sunday 00:00 of the week containing site_dt
        d = site_dt.date()
        # weekday(): Monday=0 ... Sunday=6
        days_since_sunday = (d.weekday() + 1) % 7
        sunday = d - timedelta(days=days_since_sunday)
        return sunday

    results = []

    for emp in employees:
        emp_id = emp['id']
        rate = rate_by_emp[emp_id]
        emp_shifts = shifts_by_emp[emp_id]

        # sort shifts by start time
        emp_shifts_sorted = sorted(emp_shifts, key=lambda s: s['start'])

        # produce list of paid minutes in chronological order, each with info:
        # (site_datetime_of_minute_start, is_holiday, is_night)
        # We need, for each paid minute, which week it belongs to, and whether holiday/night.
        # Minutes are ordered by occurrence across all shifts (since shifts don't overlap and we sort by start)

        all_minutes = []  # list of dicts: week, is_holiday, is_night

        for sh in emp_shifts_sorted:
            start_utc = parse_dt(sh['start'])
            end_utc = parse_dt(sh['end'])
            total_minutes = int((end_utc - start_utc).total_seconds() // 60)

            if total_minutes > break_after:
                paid_count = total_minutes - break_minutes
            else:
                paid_count = total_minutes

            # paid minutes are the first paid_count minutes (break is last break_minutes minutes)
            for i in range(paid_count):
                minute_start_utc = start_utc + timedelta(minutes=i)
                minute_site = site_time(minute_start_utc)
                date_str = minute_site.strftime('%Y-%m-%d')
                is_holiday = date_str in holidays
                hour = minute_site.hour
                # night: 22:00 to 06:00, minute beginning at 22:00 is night, minute beginning at 06:00 is not
                is_night = (hour >= 22) or (hour < 6)
                wk = week_start(minute_site)
                all_minutes.append({
                    'week': wk,
                    'is_holiday': is_holiday,
                    'is_night': is_night,
                })

        # Now group by week, in order, and within each week apply weekly_limit logic
        # all_minutes is already in chronological order since shifts sorted and no overlaps
        # group consecutive-by-week but minutes across shifts could interleave weeks in complex ways
        # since shifts sorted by start and non-overlapping, minutes are strictly in time order overall.
        # So we can process sequentially, tracking non-holiday minute count per week for overtime.

        week_data = {}  # week -> {'non_holiday_count': int, 'minutes': list}

        for m in all_minutes:
            wk = m['week']
            if wk not in week_data:
                week_data[wk] = {'non_holiday_count': 0, 'minutes': []}
            week_data[wk]['minutes'].append(m)

        for wk, wd in week_data.items():
            count_non_holiday = 0
            paid_minutes_total = 0
            overtime_minutes_total = 0
            pay_total = Decimal(0)

            rate_per_minute = Decimal(rate) / Decimal(60)

            for m in wd['minutes']:
                paid_minutes_total += 1
                is_overtime = False
                if not m['is_holiday']:
                    count_non_holiday += 1
                    if count_non_holiday > weekly_limit:
                        is_overtime = True
                        overtime_minutes_total += 1

                # determine applicable percent (max of applicable)
                applicable = [0]
                if m['is_night']:
                    applicable.append(night_percent)
                if is_overtime:
                    applicable.append(overtime_percent)
                if m['is_holiday']:
                    applicable.append(holiday_percent)
                extra_percent = max(applicable)

                minute_pay = rate_per_minute * (Decimal(100) + Decimal(extra_percent)) / Decimal(100)
                pay_total += minute_pay

            # round to whole cents, half up
            pay_rounded = pay_total.quantize(Decimal('1'), rounding=ROUND_HALF_UP)

            results.append({
                'week': wk.strftime('%Y-%m-%d'),
                'employee': emp_id,
                'paid_minutes': paid_minutes_total,
                'overtime_minutes': overtime_minutes_total,
                'pay': int(pay_rounded)
            })

    # sort by week, then by employee (custom comparator: digits before letters, char by char, shorter first)
    def emp_sort_key(emp_id):
        # digits before letters when comparing same position
        # standard string comparison already does digits < letters in ASCII ('0'-'9' = 48-57, 'a'-'z' = 97-122)
        # so default string comparison works, and shorter prefix sorts first naturally
        return emp_id

    results.sort(key=lambda r: (r['week'], emp_sort_key(r['employee'])))

    return results
