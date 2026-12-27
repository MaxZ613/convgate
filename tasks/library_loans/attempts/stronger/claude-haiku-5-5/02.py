from datetime import date, timedelta


def _parse(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _fmt(d):
    return d.strftime("%Y-%m-%d")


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

    def next_open(d):
        while not is_open(d):
            d += timedelta(days=1)
        return d

    def adjusted_due(start, length):
        # last day of period starting at start with `length` calendar days,
        # moved to next open day if closed
        last = start + timedelta(days=length - 1)
        return next_open(last)

    def open_days_between(after, upto):
        # count open days d with after < d <= upto
        if upto <= after:
            return 0
        count = 0
        d = after + timedelta(days=1)
        while d <= upto:
            if is_open(d):
                count += 1
            d += timedelta(days=1)
        return count

    # Process each loan
    results = []
    # Track for suspensions: (checkin_date, member, overdue_days)
    checkins = []
    for idx, loan in enumerate(data["loans"]):
        kind = kinds[loan["kind"]]
        borrowed = _parse(loan["borrowed"])
        reserved = _parse(loan["reserved"]) if loan["reserved"] else None
        returned = _parse(loan["returned"]) if loan["returned"] else None
        requests = sorted(_parse(r) for r in loan["requests"])

        due = adjusted_due(borrowed, kind["days"])
        renewals = 0
        for req in requests:
            if returned is not None and req >= returned:
                # request after return can't happen per constraints; ignore
                pass
            if req > due:
                continue
            if renewals >= kind["max_renewals"]:
                continue
            if reserved is not None and reserved < req:
                continue
            renewals += 1
            new_due = adjusted_due(req, kind["renewal_days"])
            if new_due > due:
                due = new_due
            # else keep due as is

        if returned is not None:
            checkin = next_open(returned)
            end = checkin
        else:
            checkin = None
            end = today

        overdue_raw = open_days_between(due, end)
        overdue = 0 if overdue_raw <= grace else overdue_raw

        if checkin is not None and overdue > 0:
            checkins.append((checkin, loan["member"], overdue, idx))

        results.append({"due": _fmt(due), "renewals": renewals, "overdue": overdue})

    # Suspensions
    suspended_until = {}  # member -> last day of latest suspension
    member_next_free = {}  # member -> first free day for new suspension
    for checkin, member, overdue, _ in sorted(checkins, key=lambda x: (x[0], x[3])):
        start = checkin + timedelta(days=1)
        if member in member_next_free and member_next_free[member] > start:
            start = member_next_free[member]
        end = start + timedelta(days=overdue - 1)
        member_next_free[member] = end + timedelta(days=1)
        suspended_until[member] = end

    suspended = [
        {"member": m, "until": _fmt(u)} for m, u in suspended_until.items()
    ]
    suspended.sort(key=lambda e: (-_parse(e["until"]).toordinal(), e["member"]))

    return {"loans": results, "suspended": suspended}
