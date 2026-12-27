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

    def next_open(d):
        while not is_open(d):
            d += timedelta(days=1)
        return d

    def due_for(start, length):
        return next_open(start + timedelta(days=length - 1))

    def count_open(after, upto):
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

    loans = data["loans"]
    results = [None] * len(loans)
    # per loan state
    states = []
    for i, ln in enumerate(loans):
        k = kinds[ln["kind"]]
        borrowed = _parse(ln["borrowed"])
        due = due_for(borrowed, k["days"])
        reserved = _parse(ln["reserved"]) if ln["reserved"] else None
        returned = _parse(ln["returned"]) if ln["returned"] else None
        requests = sorted(_parse(r) for r in ln["requests"])
        renewals = 0
        for req in requests:
            # refuse if after due date at that time
            if req > due:
                continue
            if renewals >= k["max_renewals"]:
                continue
            if reserved is not None and reserved < req:
                continue
            renewals += 1
            new_due = due_for(req, k["renewal_days"])
            if new_due > due:
                due = new_due
        states.append({
            "member": ln["member"],
            "due": due,
            "renewals": renewals,
            "returned": returned,
            "borrowed": borrowed,
        })

    # compute overdue days
    checkins = []  # (checkin_day, idx, overdue)
    for i, st in enumerate(states):
        if st["returned"] is not None:
            ci = next_open(st["returned"])
            od = count_open(st["due"], ci)
            if od <= grace:
                od = 0
            st["overdue"] = od
            if od > 0:
                checkins.append((ci, i))
        else:
            od = count_open(st["due"], today)
            if od <= grace:
                od = 0
            st["overdue"] = od

    # suspensions
    member_items = {}
    for ci, i in checkins:
        member_items.setdefault(states[i]["member"], []).append((ci, i))

    suspended_until = {}
    for member, items in member_items.items():
        items.sort()
        cur_end = None  # last day of running suspension
        last_end = None
        for ci, i in items:
            od = states[i]["overdue"]
            start = ci + timedelta(days=1)
            if cur_end is not None and cur_end >= start:
                start = cur_end + timedelta(days=1)
            end = start + timedelta(days=od - 1)
            cur_end = end
            last_end = end
        suspended_until[member] = last_end

    out_loans = []
    for st in states:
        out_loans.append({
            "due": _fmt(st["due"]),
            "renewals": st["renewals"],
            "overdue": st["overdue"],
        })

    susp = [{"member": m, "until": _fmt(u)} for m, u in suspended_until.items()]
    susp.sort(key=lambda e: (-_parse(e["until"]).toordinal(), e["member"]))

    return {"loans": out_loans, "suspended": susp}
