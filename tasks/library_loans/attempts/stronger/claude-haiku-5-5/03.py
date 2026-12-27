from datetime import date, timedelta


def _parse(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _fmt(d):
    return d.isoformat()


def solve(data):
    today = _parse(data["today"])
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])
    closed_dates = {_parse(s) for s in data["closed_dates"]}
    open_dates = {_parse(s) for s in data["open_dates"]}
    kinds = data["kinds"]

    def is_open(d):
        if d in open_dates:
            return True
        if d in closed_dates:
            return False
        return d.isoweekday() not in closed_weekdays

    def next_open(d):
        while not is_open(d):
            d += timedelta(days=1)
        return d

    def due_for(start, length):
        return next_open(start + timedelta(days=length - 1))

    def open_days_between(after, upto):
        # open days strictly after `after`, up to and including `upto`
        if upto <= after:
            return 0
        count = 0
        d = after + timedelta(days=1)
        while d <= upto:
            if is_open(d):
                count += 1
            d += timedelta(days=1)
        return count

    loans = data["loans"]
    n = len(loans)

    # Per-loan processing. Renewal decisions depend only on the loan itself
    # and on its reservation, so each loan can be processed independently.
    results = [None] * n
    # Check-in events for suspension computation: (checkin_date, member, overdue)
    checkins = []

    for idx, loan in enumerate(loans):
        kind = kinds[loan["kind"]]
        borrowed = _parse(loan["borrowed"])
        due = due_for(borrowed, kind["days"])
        renewals = 0
        reserved = _parse(loan["reserved"]) if loan["reserved"] else None
        requests = sorted(_parse(s) for s in loan["requests"])
        for req in requests:
            if req > due:
                continue
            if renewals >= kind["max_renewals"]:
                continue
            if reserved is not None and reserved < req:
                continue
            renewals += 1
            new_due = due_for(req, kind["renewal_days"])
            if new_due > due:
                due = new_due

        returned = _parse(loan["returned"]) if loan["returned"] else None
        if returned is not None:
            checkin = next_open(returned)
            overdue_raw = open_days_between(due, checkin)
        else:
            checkin = None
            overdue_raw = open_days_between(due, today)

        overdue = 0 if overdue_raw <= grace else overdue_raw

        results[idx] = {"due": _fmt(due), "renewals": renewals, "overdue": overdue}
        if checkin is not None and overdue > 0:
            checkins.append((checkin, loan["member"], overdue))

    # Suspensions: per member, in order of check-in.
    by_member = {}
    for checkin, member, overdue in checkins:
        by_member.setdefault(member, []).append((checkin, overdue))

    suspended = []
    for member, items in by_member.items():
        items.sort(key=lambda t: t[0])
        current_end = None  # last day of the running suspension chain
        for checkin, overdue in items:
            start = checkin + timedelta(days=1)
            if current_end is not None and current_end >= start:
                start = current_end + timedelta(days=1)
            end = start + timedelta(days=overdue - 1)
            current_end = end
        suspended.append((current_end, member))

    suspended.sort(key=lambda t: (-t[0].toordinal(), t[1]))
    susp_out = [{"member": m, "until": _fmt(u)} for u, m in suspended]

    return {"loans": results, "suspended": susp_out}
