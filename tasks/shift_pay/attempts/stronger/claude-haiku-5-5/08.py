from datetime import datetime, timedelta, timezone, date


def _parse_utc(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)


def _parse_offset(s):
    sign = 1 if s[0] == "+" else -1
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

    # Collect paid minutes per (employee, week) in chronological order.
    # Each record: (utc_minute_datetime, site_local_datetime, paid_flag)
    # We build a list of paid minute records per employee, sorted by time.
    per_emp = {eid: [] for eid in rates}

    for sh in data["shifts"]:
        eid = sh["employee"]
        start = _parse_utc(sh["start"])
        end = _parse_utc(sh["end"])
        total = int((end - start).total_seconds() // 60)
        paid_len = total
        if total > break_after:
            paid_len = total - break_minutes
        # Paid minutes are the first paid_len minutes of the shift.
        for i in range(paid_len):
            utc_t = start + timedelta(minutes=i)
            local_t = utc_t + offset
            per_emp[eid].append(local_t.replace(tzinfo=None))

    # Sort each employee's minutes chronologically (already in order per shift,
    # but shifts may be unordered).
    results = []
    for eid, mins in per_emp.items():
        if not mins:
            continue
        mins.sort()
        rate = rates[eid]

        # Group by week.
        weeks = {}
        for t in mins:
            d = t.date()
            # Sunday-based week start: Python weekday(): Monday=0..Sunday=6
            days_since_sunday = (d.weekday() + 1) % 7
            wstart = d - timedelta(days=days_since_sunday)
            weeks.setdefault(wstart, []).append(t)

        for wstart in sorted(weeks):
            wmins = weeks[wstart]
            paid_minutes = len(wmins)
            # Regular/overtime split: holiday minutes excluded from the count.
            nonhol_seen = 0
            is_ot = []
            for t in wmins:
                if t.date() in holidays:
                    is_ot.append(False)
                else:
                    nonhol_seen += 1
                    is_ot.append(nonhol_seen > weekly_limit)
            overtime_minutes = sum(1 for x in is_ot if x)

            # Pay in units of cents * 60 to keep exact arithmetic:
            # each minute contributes rate * (100 + pct) / 100 / 60 cents
            # => total numerator over (100*60) denominator.
            num = 0
            for t, ot in zip(wmins, is_ot):
                pcts = []
                h = t.hour
                if h >= 22 or h < 6:
                    pcts.append(night_pct)
                if ot:
                    pcts.append(ot_pct)
                if t.date() in holidays:
                    pcts.append(hol_pct)
                best = max(pcts) if pcts else 0
                num += rate * (100 + best)
            # pay_cents = num / (100 * 60)
            den = 6000
            pay = (2 * num + den) // (2 * den)  # round half up

            results.append({
                "week": wstart.isoformat(),
                "employee": eid,
                "paid_minutes": paid_minutes,
                "overtime_minutes": overtime_minutes,
                "pay": pay,
            })

    def emp_key(s):
        # digits before letters, shorter before longer prefix: plain string
        # comparison gives digits (0x30-0x39) before letters (0x61-0x7a).
        return s

    results.sort(key=lambda r: (r["week"], emp_key(r["employee"])))
    return results
