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

    def next_open(d):
        # if d is open, return d; else find next open day after d
        while not is_open(d):
            d = d + timedelta(days=1)
        return d

    def next_open_after(d):
        d = d + timedelta(days=1)
        while not is_open(d):
            d = d + timedelta(days=1)
        return d

    def count_open_days_between(start, end):
        # open days strictly after start, up to and including end
        if end < start:
            return 0
        cnt = 0
        d = start + timedelta(days=1)
        while d <= end:
            if is_open(d):
                cnt += 1
            d += timedelta(days=1)
        return cnt

    results = []
    # for suspensions: list of (checkin_date, member, overdue_days) in order of checkin
    checkins = []

    for idx, loan in enumerate(loans_in):
        member = loan["member"]
        kind = loan["kind"]
        borrowed = date.fromisoformat(loan["borrowed"])
        requests = sorted(date.fromisoformat(r) for r in loan["requests"])
        reserved = date.fromisoformat(loan["reserved"]) if loan["reserved"] else None
        returned = date.fromisoformat(loan["returned"]) if loan["returned"] else None

        kind_info = kinds[kind]
        days = kind_info["days"]
        renewal_days = kind_info["renewal_days"]
        max_renewals = kind_info["max_renewals"]

        # initial due date
        last_day = borrowed + timedelta(days=days)
        due = next_open(last_day)

        renewals = 0
        for req in requests:
            if req > due:
                continue
            if renewals >= max_renewals:
                continue
            if reserved is not None and reserved < req:
                continue
            # grant
            new_last_day = req + timedelta(days=renewal_days)
            new_due = next_open(new_last_day)
            if new_due < due:
                new_due = due
            due = new_due
            renewals += 1

        # determine checkin date
        if returned is not None:
            checkin = next_open(returned)
        else:
            checkin = None

        if checkin is not None:
            overdue_end = checkin
        else:
            overdue_end = today

        overdue = count_open_days_between(due, overdue_end)
        if overdue <= grace:
            overdue = 0

        results.append({"due": due.isoformat(), "renewals": renewals, "overdue": overdue})

        if checkin is not None and overdue > 0:
            checkins.append((checkin, idx, member, overdue))

    # Now compute suspensions
    # group by member, sort their checkins by checkin date (order of checked in)
    checkins.sort(key=lambda x: (x[0], x[1]))

    member_suspend_end = {}  # member -> current end date of suspension chain
    for checkin, idx, member, overdue in checkins:
        start = checkin + timedelta(days=1)
        if member in member_suspend_end:
            prev_end = member_suspend_end[member]
            if prev_end >= start:
                start = prev_end + timedelta(days=1)
        end = start + timedelta(days=overdue - 1)
        member_suspend_end[member] = end

    suspended_list = [{"member": m, "until": d.isoformat()} for m, d in member_suspend_end.items()]
    suspended_list.sort(key=lambda x: (x["until"], x["member"]), reverse=False)
    # need latest until first, then alphabetical for same until
    suspended_list.sort(key=lambda x: x["member"])
    suspended_list.sort(key=lambda x: x["until"], reverse=True)

    return {"loans": results, "suspended": suspended_list}
