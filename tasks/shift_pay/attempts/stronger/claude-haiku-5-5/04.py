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

    # Per (week, employee): list of paid minute records, collected then processed in time order.
    # Each record: (utc_minute_datetime_key, site_local_datetime, is_holiday, is_night)
    # We collect all paid minutes per employee and week, then sort by time.
    per_key = {}  # (week_str, emp) -> list of (utc_dt, local_dt)

    for sh in sorted(data["shifts"], key=lambda s: (s["employee"], s["start"])):
        emp = sh["employee"]
        start = _parse_utc(sh["start"])
        end = _parse_utc(sh["end"])
        total = int((end - start).total_seconds() // 60)
        if total > break_after:
            paid_len = total - break_minutes
        else:
            paid_len = total
        for i in range(paid_len):
            utc_dt = start + timedelta(minutes=i)
            local = utc_dt + offset
            d = local.date()
            # Sunday-based week start
            days_since_sunday = (local.weekday() + 1) % 7
            week_start = d - timedelta(days=days_since_sunday)
            key = (week_start, emp)
            per_key.setdefault(key, []).append((utc_dt, local))

    results = []
    for (week_start, emp), mins in per_key.items():
        mins.sort(key=lambda t: t[0])
        regular_used = 0
        paid_total = 0
        ot_total = 0
        cents_x = 0  # accumulate in units of (cents * 60) to keep exact: rate/60 per minute
        rate = rates[emp]
        for utc_dt, local in mins:
            d = local.date()
            is_hol = d in holidays
            hm = local.hour * 60 + local.minute
            is_night = hm >= 22 * 60 or hm < 6 * 60
            if is_hol:
                is_ot = False
            else:
                if regular_used < weekly_limit:
                    is_ot = False
                    regular_used += 1
                else:
                    is_ot = True
            paid_total += 1
            if is_ot:
                ot_total += 1
            pcts = []
            if is_night:
                pcts.append(night_pct)
            if is_ot:
                pcts.append(ot_pct)
            if is_hol:
                pcts.append(hol_pct)
            pct = max(pcts) if pcts else 0
            # minute pay in cents = rate/60 * (100+pct)/100 = rate*(100+pct)/6000
            cents_x += rate * (100 + pct)  # scaled by 6000
        # round(cents_x / 6000) half up
        num = cents_x
        den = 6000
        pay = (2 * num + den) // (2 * den)
        results.append({
            "week": week_start.isoformat(),
            "employee": emp,
            "paid_minutes": paid_total,
            "overtime_minutes": ot_total,
            "pay": pay,
        })

    def emp_sort_key(s):
        return s

    results.sort(key=lambda r: (r["week"], r["employee"]))
    return results
