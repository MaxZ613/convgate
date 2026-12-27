from datetime import date, timedelta


def _d(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _s(d):
    return d.isoformat()


def solve(data):
    today = _d(data["today"])
    grace = data["grace"]
    closed_wd = set(data["closed_weekdays"])
    closed_dates = {_d(x) for x in data["closed_dates"]}
    open_dates = {_d(x) for x in data["open_dates"]}
    kinds = data["kinds"]

    def is_open(d):
        if d in open_dates:
            return True
        if d in closed_dates:
            return False
        return d.isoweekday() not in closed_wd

    def next_open(d):
        while not is_open(d):
            d += timedelta(days=1)
        return d

    def due_from(start, length):
        # last day of period starting at `start` of `length` days, moved to next open day
        last = start + timedelta(days=length - 1)
        return next_open(last)

    def open_days_between(after, upto):
        # open days strictly after `after`, up to and including `upto`
        if upto <= after:
            return 0
        cnt = 0
        d = after + timedelta(days=1)
        while d <= upto:
            if is_open(d):
                cnt += 1
            d += timedelta(days=1)
        return cnt

    results = []
    suspensions = {}  # member -> list of (checkin_date, overdue)

    for loan in data["loans"]:
        kind = kinds[loan["kind"]]
        borrowed = _d(loan["borrowed"])
        reserved = _d(loan["reserved"]) if loan["reserved"] else None
        returned = _d(loan["returned"]) if loan["returned"] else None
        requests = sorted(_d(x) for x in loan["requests"])

        due = due_from(borrowed, kind["days"])
        renewals = 0

        for req in requests:
            if req > due:
                continue
            if renewals >= kind["max_renewals"]:
                continue
            if reserved is not None and reserved < req:
                continue
            renewals += 1
            new_due = due_from(req, kind["renewal_days"])
            if new_due > due:
                due = new_due

        if returned is not None:
            checkin = next_open(returned)
            overdue_raw = open_days_between(due, checkin)
            is_out = False
        else:
            checkin = None
            overdue_raw = open_days_between(due, today)
            is_out = True

        overdue = 0 if overdue_raw <= grace else overdue_raw

        results.append({"due": _s(due), "renewals": renewals, "overdue": overdue})

        if not is_out and overdue > 0:
            suspensions.setdefault(loan["member"], []).append((checkin, overdue))

    suspended = []
    for member, items in suspensions.items():
        items.sort(key=lambda t: t[0])
        cur_end = None
        last_until = None
        for checkin, overdue in items:
            start = checkin + timedelta(days=1)
            if cur_end is not None and cur_end >= start:
                start = cur_end + timedelta(days=1)
            end = start + timedelta(days=overdue - 1)
            cur_end = end
            last_until = end
        suspended.append((member, last_until))

    suspended.sort(key=lambda t: (-t[1].toordinal(), t[0]))

    return {
        "loans": results,
        "suspended": [{"member": m, "until": _s(u)} for m, u in suspended],
    }
