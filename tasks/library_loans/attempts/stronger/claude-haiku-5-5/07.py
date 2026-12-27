from datetime import date, timedelta

def solve(data):
    today = date.fromisoformat(data["today"])
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])
    closed_dates = {date.fromisoformat(d) for d in data["closed_dates"]}
    open_dates = {date.fromisoformat(d) for d in data["open_dates"]}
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

    def due_for(start, length):
        return next_open_on_or_after(start + timedelta(days=length - 1))

    def count_open_between_exclusive_inclusive(a, b):
        # open days d with a < d <= b
        if b <= a:
            return 0
        cnt = 0
        d = a + timedelta(days=1)
        while d <= b:
            if is_open(d):
                cnt += 1
            d += timedelta(days=1)
        return cnt

    # Process loans
    loan_results = []
    checkins = []  # (checkin_date, member, overdue, index)
    for idx, loan in enumerate(data["loans"]):
        kind = kinds[loan["kind"]]
        days = kind["days"]
        rdays = kind["renewal_days"]
        maxr = kind["max_renewals"]
        borrowed = date.fromisoformat(loan["borrowed"])
        reserved = date.fromisoformat(loan["reserved"]) if loan["reserved"] else None
        returned = date.fromisoformat(loan["returned"]) if loan["returned"] else None

        due = due_for(borrowed, days)
        renewals = 0
        for req_s in sorted(loan["requests"]):
            req = date.fromisoformat(req_s)
            if returned is not None and req >= returned:
                # request after return is not meaningful; skip (guaranteed not to happen)
                continue
            if req > due:
                continue
            if renewals >= maxr:
                continue
            if reserved is not None and reserved < req:
                continue
            renewals += 1
            new_due = due_for(req, rdays)
            if new_due > due:
                due = new_due

        if returned is not None:
            checkin = next_open_on_or_after(returned)
            end = checkin
        else:
            checkin = None
            end = today

        overdue_raw = count_open_between_exclusive_inclusive(due, end) if end > due else 0
        overdue = 0 if overdue_raw <= grace else overdue_raw

        loan_results.append({"due": due, "renewals": renewals, "overdue": overdue,
                             "member": loan["member"]})
        if checkin is not None and overdue > 0:
            checkins.append((checkin, loan["member"], overdue, idx))

    # Suspensions
    checkins.sort(key=lambda x: (x[0], x[3]))
    member_end = {}  # member -> last day of latest suspension
    for checkin, member, overdue, _ in checkins:
        start = checkin + timedelta(days=1)
        if member in member_end and member_end[member] >= start:
            start = member_end[member] + timedelta(days=1)
        end = start + timedelta(days=overdue - 1)
        member_end[member] = end

    loans_out = [{"due": r["due"].isoformat(), "renewals": r["renewals"], "overdue": r["overdue"]}
                 for r in loan_results]
    suspended = [{"member": m, "until": e.isoformat()} for m, e in member_end.items()]
    suspended.sort(key=lambda x: (-date.fromisoformat(x["until"]).toordinal(), x["member"]))

    return {"loans": loans_out, "suspended": suspended}
