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

    def next_open_on_or_after(d):
        while not is_open(d):
            d += timedelta(days=1)
        return d

    def count_open_between(after, upto):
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

    def period_due(start, length):
        last = start + timedelta(days=length - 1)
        return next_open_on_or_after(last)

    # Process loans
    loan_results = []
    checkins = []  # (checkin_day, member, overdue, index)
    for idx, loan in enumerate(data["loans"]):
        kind = kinds[loan["kind"]]
        borrowed = _parse(loan["borrowed"])
        due = period_due(borrowed, kind["days"])
        renewals = 0
        reserved = _parse(loan["reserved"]) if loan["reserved"] else None
        requests = sorted(_parse(s) for s in loan["requests"])
        returned = _parse(loan["returned"]) if loan["returned"] else None

        for req in requests:
            if returned is not None and req >= returned:
                # request after return should not happen; ignore
                continue
            if req > due:
                continue
            if renewals >= kind["max_renewals"]:
                continue
            if reserved is not None and reserved < req:
                continue
            renewals += 1
            new_due = period_due(req, kind["renewal_days"])
            if new_due > due:
                due = new_due

        if returned is not None:
            checkin = next_open_on_or_after(returned)
            overdue_raw = count_open_between(due, checkin)
            checkins.append((checkin, loan["member"], overdue_raw if overdue_raw > grace else 0, idx))
        else:
            checkin = None
            overdue_raw = count_open_between(due, today)
        overdue = overdue_raw if overdue_raw > grace else 0

        loan_results.append({"due": _fmt(due), "renewals": renewals, "overdue": overdue})

    # Suspensions
    checkins.sort(key=lambda t: (t[0], t[3]))
    member_end = {}  # member -> last suspension end date
    for checkin, member, overdue, _ in checkins:
        if overdue <= 0:
            continue
        start = checkin + timedelta(days=1)
        prev = member_end.get(member)
        if prev is not None and prev >= start:
            start = prev + timedelta(days=1)
        end = start + timedelta(days=overdue - 1)
        member_end[member] = end

    suspended = [{"member": m, "until": _fmt(e)} for m, e in member_end.items()]
    suspended.sort(key=lambda x: (-_parse(x["until"]).toordinal(), x["member"]))

    return {"loans": loan_results, "suspended": suspended}
