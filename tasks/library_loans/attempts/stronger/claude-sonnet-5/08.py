from datetime import date, timedelta

def solve(data):
    today = date.fromisoformat(data["today"])
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])
    closed_dates = set(date.fromisoformat(d) for d in data["closed_dates"])
    open_dates = set(date.fromisoformat(d) for d in data["open_dates"])
    kinds = data["kinds"]
    loans_in = data["loans"]

    def is_open(d):
        if d in open_dates:
            return True
        if d in closed_dates:
            return False
        if d.isoweekday() in closed_weekdays:
            return False
        return True

    def next_open_day(d):
        # if d is open, return d; else find next open day after d
        while not is_open(d):
            d += timedelta(days=1)
        return d

    def next_open_after(d):
        # strictly next open day after d
        d = d + timedelta(days=1)
        while not is_open(d):
            d += timedelta(days=1)
        return d

    def count_open_days_between(start_excl, end_incl):
        # count open days strictly after start_excl, up to and including end_incl
        if end_incl < start_excl:
            return 0
        cnt = 0
        d = start_excl + timedelta(days=1)
        while d <= end_incl:
            if is_open(d):
                cnt += 1
            d += timedelta(days=1)
        return cnt

    results = []
    # member -> list of (checkin_date, overdue_days) in order of checkin
    member_checkins = []

    for loan in loans_in:
        kind = loan["kind"]
        kinfo = kinds[kind]
        days = kinfo["days"]
        renewal_days = kinfo["renewal_days"]
        max_renewals = kinfo["max_renewals"]
        borrowed = date.fromisoformat(loan["borrowed"])
        requests = sorted(date.fromisoformat(r) for r in loan["requests"])
        reserved = date.fromisoformat(loan["reserved"]) if loan["reserved"] else None
        returned = date.fromisoformat(loan["returned"]) if loan["returned"] else None

        # initial due date
        last_day = borrowed + timedelta(days=days - 1)
        due = next_open_day(last_day)

        renewals = 0
        for req in requests:
            if req > due:
                continue
            if renewals >= max_renewals:
                continue
            if reserved is not None and reserved < req:
                continue
            # grant
            renewals += 1
            new_last_day = req + timedelta(days=renewal_days - 1)
            new_due = next_open_day(new_last_day)
            if new_due > due:
                due = new_due
            # if new_due <= due, due stays the same (already set), renewal still counted

        # checkin date
        if returned is not None:
            checkin = next_open_day(returned)
        else:
            checkin = None

        # overdue days
        if checkin is not None:
            overdue = count_open_days_between(due, checkin)
        else:
            overdue = count_open_days_between(due, today)

        if overdue <= grace:
            overdue = 0

        results.append({
            "due": due.isoformat(),
            "renewals": renewals,
            "overdue": overdue
        })

        if checkin is not None and overdue > 0:
            member_checkins.append((loan["member"], checkin, overdue))

    # compute suspensions per member
    # sort by checkin date (order in which items were checked in)
    member_checkins.sort(key=lambda x: x[1])

    member_suspend_end = {}  # member -> current end date of suspension chain

    for member, checkin, overdue in member_checkins:
        start = checkin + timedelta(days=1)
        if member in member_suspend_end:
            prev_end = member_suspend_end[member]
            if prev_end >= start:
                start = prev_end + timedelta(days=1)
        end = start + timedelta(days=overdue - 1)
        member_suspend_end[member] = end

    suspended_list = []
    for member, until in member_suspend_end.items():
        suspended_list.append({"member": member, "until": until.isoformat()})

    suspended_list.sort(key=lambda x: (-_date_key(x["until"]), x["member"]))

    return {"loans": results, "suspended": suspended_list}


def _date_key(s):
    d = date.fromisoformat(s)
    return d.toordinal()
