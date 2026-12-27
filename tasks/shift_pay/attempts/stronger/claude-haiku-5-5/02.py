from datetime import datetime, timedelta, timezone, date


def _parse_utc(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)


def _parse_offset(s):
    sign = -1 if s[0] == "-" else 1
    hh, mm = s[1:].split(":")
    return sign * timedelta(hours=int(hh), minutes=int(mm))


def solve(data):
    site = data["site"]
    rules = data["rules"]
    offset = _parse_offset(site["utc_offset"])
    holidays = set(date.fromisoformat(h) for h in site["holidays"])
    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_pct = rules["night_percent"]
    ot_pct = rules["overtime_percent"]
    hol_pct = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}

    # Per (week_start, employee): list of (minute_local_datetime, is_paid_minute_info)
    # We process per employee, sorted chronologically, to compute overtime in order.
    shifts_by_emp = {}
    for s in data["shifts"]:
        shifts_by_emp.setdefault(s["employee"], []).append(s)

    # results[(week, emp)] = dict accumulators
    results = {}

    def week_start_of(local_dt):
        d = local_dt.date()
        # Python weekday: Monday=0 ... Sunday=6; days since Sunday = (weekday+1)%7
        back = (d.weekday() + 1) % 7
        return d - timedelta(days=back)

    for emp_id, emp_shifts in shifts_by_emp.items():
        rate = rates[emp_id]
        # Build paid minute list (in UTC order), each with local time info.
        paid_minutes = []  # list of (local_start_datetime_naive) for each paid minute
        for s in sorted(emp_shifts, key=lambda x: _parse_utc(x["start"])):
            start = _parse_utc(s["start"])
            end = _parse_utc(s["end"])
            total = int((end - start).total_seconds() // 60)
            if total > break_after:
                paid_end = end - timedelta(minutes=break_minutes)
            else:
                paid_end = end
            m = start
            while m < paid_end:
                local = (m + offset).replace(tzinfo=None)
                paid_minutes.append(local)
                m += timedelta(minutes=1)

        # Group by week, preserving chronological order.
        week_counts = {}  # week -> count of regular-counting minutes so far
        for local in paid_minutes:
            wk = week_start_of(local)
            is_hol = local.date() in holidays
            key = (wk, emp_id)
            acc = results.get(key)
            if acc is None:
                acc = {"paid": 0, "ot": 0, "cents": 0}  # cents as fraction numerator over 60
                results[key] = acc
            acc["paid"] += 1
            # Overtime determination
            if is_hol:
                is_ot = False
            else:
                cnt = week_counts.get(wk, 0)
                is_ot = cnt >= weekly_limit
                week_counts[wk] = cnt + 1
            if is_ot:
                acc["ot"] += 1
            # Night: 22:00 <= t < 06:00
            hour = local.hour
            is_night = hour >= 22 or hour < 6
            # Extras percentages applicable
            applicable = []
            if is_night:
                applicable.append(night_pct)
            if is_ot:
                applicable.append(ot_pct)
            if is_hol:
                applicable.append(hol_pct)
            pct = max(applicable) if applicable else 0
            # Minute pay in cents = rate/60 * (100+pct)/100
            # Store numerator scaled: rate * (100+pct) over denominator 6000
            acc["cents"] += rate * (100 + pct)

    out = []
    for (wk, emp_id), acc in results.items():
        # pay = cents_numerator / 6000, round half up
        num = acc["cents"]
        den = 6000
        pay = (2 * num + den) // (2 * den)
        out.append((wk, emp_id, acc))

    def emp_key(s):
        return s

    out.sort(key=lambda t: (t[0], t[1]))

    return [
        {
            "week": wk.isoformat(),
            "employee": emp_id,
            "paid_minutes": acc["paid"],
            "overtime_minutes": acc["ot"],
            "pay": (2 * acc["cents"] + 6000) // (2 * 6000),
        }
        for wk, emp_id, acc in out
    ]
