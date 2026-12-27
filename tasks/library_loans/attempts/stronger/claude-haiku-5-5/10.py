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
    closed_dates = {_parse(x) for x in data["closed_dates"]}
    open_dates = {_parse(x) for x in data["open_dates"]}
    kinds = data["kinds"]

    def is_open(d):
        if d in open_dates:
            return True
        if d in closed_dates:
            return False
        return d.isoweekday() not in closed_weekdays

    def next_open_on_or_after(d):
        while not is_open(d):
            d += timedelta(days=1)
        return d

    def count_open_days_after(start, end):
        # open days strictly after `start`, up to and including `end`
        if end <= start:
            return 0
        cnt = 0
        d = start + timedelta(days=1)
        while d <= end:
            if is_open(d):
                cnt += 1
            d += timedelta(days=1)
        return cnt

    # Process loans
    loan_results = [None] * len(data["loans"])
    # For suspensions: collect (checkin_date, member, overdue) for returned items with overdue>0
    checkins = []

    for idx, loan in enumerate(data["loans"]):
        kind = kinds[loan["kind"]]
        days = kind["days"]
        renewal_days = kind["renewal_days"]
        max_ren = kind["max_renewals"]

        borrowed = _parse(loan["borrowed"])
        due = next_open_on_or_after(borrowed + timedelta(days=days - 1))
        reserved = _parse(loan["reserved"]) if loan["reserved"] is not None else None
        returned = _parse(loan["returned"]) if loan["returned"] is not None else None

        requests = sorted(_parse(r) for r in loan["requests"])
        renewals = 0
        for req in requests:
            if req > due:
                continue
            if renewals >= max_ren:
                continue
            if reserved is not None and reserved < req:
                continue
            renewals += 1
            new_due = next_open_on_or_after(req + timedelta(days=renewal_days - 1))
            if new_due > due:
                due = new_due
            # else keep the existing due date

        if returned is not None:
            checkin = next_open_on_or_after(returned)
            overdue = count_open_days_after(due, checkin)
        else:
            checkin = None
            overdue = count_open_days_after(due, today)

        if overdue <= grace:
            overdue = 0

        loan_results[idx] = {
            "due": _fmt(due),
            "renewals": renewals,
            "overdue": overdue,
        }
        if returned is not None and overdue > 0:
            checkins.append((checkin, loan["member"], overdue))

    # Suspensions
    checkins.sort(key=lambda t: t[0])
    member_end = {}  # member -> last suspension end date
    member_last_until = {}
    for checkin, member, overdue in checkins:
        start = checkin + timedelta(days=1)
        if member in member_end and member_end[member] >= start:
            start = member_end[member] + timedelta(days=1)
        end = start + timedelta(days=overdue - 1)
        member_end[member] = end

    suspended = [{"member": m, "until": _fmt(e)} for m, e in member_end.items()]
    suspended.sort(key=lambda x: (-_parse(x["until"]).toordinal(), x["member"]))

    return {"loans": loan_results, "suspended": suspended}
