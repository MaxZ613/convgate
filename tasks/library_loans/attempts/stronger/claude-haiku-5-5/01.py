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
    closed_dates = set(_parse(x) for x in data["closed_dates"])
    open_dates = set(_parse(x) for x in data["open_dates"])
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

    loans_out = [None] * len(data["loans"])
    # per-loan processing
    checkins = []  # (checkin_date, member, overdue, index)

    for idx, loan in enumerate(data["loans"]):
        kind = kinds[loan["kind"]]
        borrowed = _parse(loan["borrowed"])
        due = due_for(borrowed, kind["days"])
        renewals = 0
        reserved = _parse(loan["reserved"]) if loan["reserved"] else None
        requests = sorted(_parse(r) for r in loan["requests"])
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
            overdue = 0 if overdue_raw <= grace else overdue_raw
            checkins.append((checkin, loan["member"], overdue, idx))
        else:
            overdue_raw = open_days_between(due, today)
            overdue = 0 if overdue_raw <= grace else overdue_raw
        loans_out[idx] = {"due": _fmt(due), "renewals": renewals, "overdue": overdue}

    # suspensions
    checkins.sort(key=lambda t: (t[0], t[3]))
    member_end = {}  # member -> last suspension end date
    for checkin, member, overdue, _ in sorted(
        checkins, key=lambda t: (t[0], t[3])
    ):
        if overdue <= 0:
            continue
        start = checkin + timedelta(days=1)
        prev = member_end.get(member)
        if prev is not None and prev >= start:
            start = prev + timedelta(days=1)
        end = start + timedelta(days=overdue - 1)
        member_end[member] = end

    suspended = [
        {"member": m, "until": _fmt(e)} for m, e in member_end.items()
    ]
    suspended.sort(key=lambda x: (-_parse(x["until"]).toordinal(), x["member"]))

    return {"loans": loans_out, "suspended": suspended}
