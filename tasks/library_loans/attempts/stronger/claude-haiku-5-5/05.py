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

    def due_from(start, length):
        return next_open_on_or_after(start + timedelta(days=length - 1))

    def count_open_between(after, upto_inclusive):
        # number of open days d with after < d <= upto_inclusive
        if upto_inclusive <= after:
            return 0
        cnt = 0
        d = after + timedelta(days=1)
        while d <= upto_inclusive:
            if is_open(d):
                cnt += 1
            d += timedelta(days=1)
        return cnt

    def nth_open_after(after, n):
        # date of the n-th open day strictly after `after` (n >= 1)
        d = after
        k = 0
        while True:
            d += timedelta(days=1)
            if is_open(d):
                k += 1
                if k == n:
                    return d

    # Process each loan's renewal history.
    results = []
    for loan in data["loans"]:
        kind = kinds[loan["kind"]]
        borrowed = date.fromisoformat(loan["borrowed"])
        reserved = date.fromisoformat(loan["reserved"]) if loan["reserved"] else None
        returned = date.fromisoformat(loan["returned"]) if loan["returned"] else None
        requests = sorted(date.fromisoformat(r) for r in loan["requests"])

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
            end = next_open_on_or_after(returned)
        else:
            end = today
        overdue = count_open_between(due, end) if end > due else 0
        if overdue <= grace:
            overdue = 0

        results.append({
            "member": loan["member"],
            "due": due,
            "renewals": renewals,
            "overdue": overdue,
            "checkin": returned,
            "checkin_eff": next_open_on_or_after(returned) if returned is not None else None,
        })

    # Suspensions: items returned (with overdue > 0), ordered by check-in.
    suspensions = {}  # member -> list of (start, end)
    by_member = {}
    for r in results:
        if r["checkin_eff"] is not None and r["overdue"] > 0:
            by_member.setdefault(r["member"], []).append(r)

    for member, items in by_member.items():
        items.sort(key=lambda r: r["checkin_eff"])
        busy_until = None  # last day of the latest running suspension
        for it in items:
            start = it["checkin_eff"] + timedelta(days=1)
            if busy_until is not None and busy_until >= start:
                start = busy_until + timedelta(days=1)
            end = start + timedelta(days=it["overdue"] - 1)
            busy_until = end
            suspensions.setdefault(member, []).append(end)

    suspended = [
        {"member": m, "until": max(ends).isoformat()}
        for m, ends in suspensions.items()
    ]
    suspended.sort(key=lambda e: (-date.fromisoformat(e["until"]).toordinal(), e["member"]))

    loans_out = [
        {"due": r["due"].isoformat(), "renewals": r["renewals"], "overdue": r["overdue"]}
        for r in results
    ]
    return {"loans": loans_out, "suspended": suspended}
