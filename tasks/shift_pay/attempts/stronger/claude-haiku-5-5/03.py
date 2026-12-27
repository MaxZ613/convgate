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

    # Per (week, employee): list of paid minute records (sortable by time)
    # Each record: (utc_minute_datetime, site_datetime, employee)
    # We need per-week chronological order of paid minutes.
    # Build per employee list of all paid minutes in chronological order, then group by week.
    # Work at minute granularity; shifts are at most 24h so total minutes <= 100*1440.

    per_employee = {eid: [] for eid in rates}

    for sh in data["shifts"]:
        emp = sh["employee"]
        start = _parse_utc(sh["start"])
        end = _parse_utc(sh["end"])
        total = int((end - start).total_seconds() // 60)
        if total > break_after:
            paid_len = total - break_minutes
        else:
            paid_len = total
        for i in range(paid_len):
            utc_t = start + timedelta(minutes=i)
            site_t = (utc_t + offset).replace(tzinfo=None)
            per_employee[emp].append(site_t)

    # Group by week per employee
    results = []
    for eid, minutes in per_employee.items():
        if not minutes:
            continue
        minutes.sort()
        weeks = {}
        for site_t in minutes:
            d = site_t.date()
            # Sunday-start week: weekday() Monday=0..Sunday=6
            days_since_sunday = (d.weekday() + 1) % 7
            week_start = d - timedelta(days=days_since_sunday)
            weeks.setdefault(week_start, []).append(site_t)

        for week_start in sorted(weeks):
            mins = weeks[week_start]
            paid_minutes = len(mins)
            # Determine overtime: non-holiday paid minutes in order; first weekly_limit regular
            nonhol_count = 0
            ot_flags = []
            hol_flags = []
            for st in mins:
                is_hol = st.date() in holidays
                hol_flags.append(is_hol)
                if is_hol:
                    ot_flags.append(False)
                else:
                    nonhol_count += 1
                    ot_flags.append(nonhol_count > weekly_limit)
            overtime_minutes = sum(1 for f in ot_flags if f)

            # Pay in units of cents*60 to keep exact arithmetic: rate/60 per minute.
            rate = rates[eid]
            total_num = 0  # sum over minutes of rate * (100 + pct) ; cents = total_num / (60*100)
            for idx, st in enumerate(mins):
                is_night = (st.hour >= 22) or (st.hour < 6)
                pcts = []
                if is_night:
                    pcts.append(night_pct)
                if ot_flags[idx]:
                    pcts.append(ot_pct)
                if hol_flags[idx]:
                    pcts.append(hol_pct)
                extra = max(pcts) if pcts else 0
                total_num += rate * (100 + extra)
            # cents = total_num / 6000 ; round half up
            denom = 6000
            pay = (2 * total_num + denom) // (2 * denom)

            results.append({
                "week": week_start.isoformat(),
                "employee": eid,
                "paid_minutes": paid_minutes,
                "overtime_minutes": overtime_minutes,
                "pay": pay,
            })

    def emp_key(s):
        return s

    results.sort(key=lambda r: (r["week"], r["employee"]))
    return results
