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
    emp_ids = [e["id"] for e in data["employees"]]

    # Per employee, per week: list of (minute_start_utc, ...) paid minutes in order,
    # we need per-minute classification. Work per shift in order; but overtime depends on
    # chronological order within a week per employee, so collect all paid minutes first.
    # Represent paid minutes as (utc_datetime, site_datetime) generated per shift.
    minutes_by_emp = {eid: [] for eid in emp_ids}

    for sh in data["shifts"]:
        eid = sh["employee"]
        start = _parse_utc(sh["start"])
        end = _parse_utc(sh["end"])
        total = int((end - start).total_seconds() // 60)
        if total > break_after:
            paid_len = total - break_minutes
        else:
            paid_len = total
        cur = start
        for i in range(paid_len):
            minutes_by_emp[eid].append(cur + timedelta(minutes=i))
        # no need for break minutes beyond exclusion

    results = []
    for eid in emp_ids:
        mins = minutes_by_emp[eid]
        if not mins:
            continue
        mins.sort()
        rate = rates[eid]

        # Group by site-week
        weeks = {}
        for um in mins:
            st = um + offset  # naive-ish site time via aware arithmetic on utc
            sdate = st.date()
            # Sunday-based week start: weekday() Monday=0..Sunday=6
            days_since_sunday = (sdate.weekday() + 1) % 7
            wstart = sdate - timedelta(days=days_since_sunday)
            weeks.setdefault(wstart, []).append((um, st))

        for wstart in sorted(weeks):
            entries = weeks[wstart]
            # Determine overtime: non-holiday paid minutes in chronological order
            nonhol_count = 0
            flags = []  # (is_holiday, is_overtime)
            for um, st in entries:
                is_hol = st.date() in holidays
                if is_hol:
                    is_ot = False
                else:
                    nonhol_count += 1
                    is_ot = nonhol_count > weekly_limit
                flags.append((is_hol, is_ot))

            total_minutes = len(entries)
            ot_minutes = sum(1 for _, o in flags if o)

            # Pay in units of cents * 60 to keep exact: each minute gives rate/60 cents,
            # times (100 + pct)/100 for the chosen extra. Use integer numerator:
            # minute contribution = rate * (100 + p) / (60 * 100) cents.
            # Accumulate numerator N = sum rate*(100+p); pay = N / 6000 cents.
            numer = 0
            for (um, st), (is_hol, is_ot) in zip(entries, flags):
                t = sst = st.time()
                is_night = (sst.hour >= 22) or (sst.hour < 6)
                cands = [0]
                if is_night:
                    cands.append(night_pct)
                if is_ot:
                    cands.append(ot_pct)
                if is_hol:
                    cands.append(hol_pct)
                p = max(cands)
                numer += rate * (100 + p)

            # round numer/6000 half up
            pay = (2 * numer + 6000) // 12000
            results.append({
                "week": wstart.isoformat(),
                "employee": eid,
                "paid_minutes": total_minutes,
                "overtime_minutes": ot_minutes,
                "pay": pay,
            })

    def emp_key(s):
        return s

    results.sort(key=lambda r: (r["week"], r["employee"]))
    return results
