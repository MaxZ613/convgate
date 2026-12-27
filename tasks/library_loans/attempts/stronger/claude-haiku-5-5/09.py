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

    def count_open_between(after, upto):
        # number of open days in (after, upto], i.e. strictly after `after`, up to and including `upto`
        if upto <= after:
            return 0
        cnt = 0
        d = after + timedelta(days=1)
        while d <= upto:
            if is_open(d):
                cnt += 1
            d += timedelta(days=1)
        return cnt

    def due_from_start(start, length):
        return next_open_on_or_after(start + timedelta(days=length - 1))

    # Prepare loan states
    states = []
    for idx, ln in enumerate(data["loans"]):
        k = kinds[ln["kind"]]
        borrowed = _parse(ln["borrowed"])
        returned = _parse(ln["returned"]) if ln["returned"] is not None else None
        reserved = _parse(ln["reserved"]) if ln["reserved"] is not None else None
        requests = sorted(_parse(x) for x in ln["requests"])
        due = due_from_start(borrowed, k["days"])
        states.append({
            "idx": idx,
            "member": ln["member"],
            "k": k,
            "borrowed": borrowed,
            "returned": returned,
            "reserved": reserved,
            "requests": requests,
            "due": due,
            "renewals": 0,
        })

    # Process renewals per loan (independent of others)
    for st in states:
        k = st["k"]
        for r in st["requests"]:
            if r > st["due"]:
                continue
            if st["renewals"] >= k["max_renewals"]:
                continue
            if st["reserved"] is not None and st["reserved"] < r:
                continue
            st["renewals"] += 1
            new_due = due_from_start(r, k["renewal_days"])
            if new_due > st["due"]:
                st["due"] = new_due
            # else keep the existing due date

    # Compute overdue
    for st in states:
        if st["returned"] is not None:
            checkin = next_open_on_or_after(st["returned"])
            end = checkin
        else:
            checkin = None
            end = today
        raw = count_open_between(st["due"], end)
        if raw <= grace:
            overdue = 0
        else:
            overdue = raw
        st["overdue"] = overdue
        st["checkin"] = checkin

    # Suspensions: process per member in check-in order
    by_member = {}
    for st in states:
        if st["checkin"] is not None and st["overdue"] > 0:
            by_member.setdefault(st["member"], []).append(st)

    suspended_until = {}
    for member, items in by_member.items():
        items.sort(key=lambda s: (s["checkin"], s["idx"]))
        cur_end = None
        for st in items:
            start = st["checkin"] + timedelta(days=1)
            if cur_end is not None and cur_end >= start:
                start = cur_end + timedelta(days=1)
            end = start + timedelta(days=st["overdue"] - 1)
            cur_end = end
        suspended_until[member] = cur_end

    loans_out = []
    for st in states:
        loans_out.append({
            "due": _fmt(st["due"]),
            "renewals": st["renewals"],
            "overdue": st["overdue"],
        })

    susp_list = [
        {"member": m, "until": _fmt(u)} for m, u in suspended_until.items()
    ]
    susp_list.sort(key=lambda x: (-_parse(x["until"]).toordinal(), x["member"]))

    return {"loans": loans_out, "suspended": susp_list}
