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

    def next_open_day_on_or_after(d):
        # if d is open, return d; else find next open day after d
        cur = d
        while not is_open(cur):
            cur += timedelta(days=1)
        return cur

    def next_open_after(d):
        cur = d + timedelta(days=1)
        while not is_open(cur):
            cur += timedelta(days=1)
        return cur

    def count_open_days_after_due_up_to(due, end):
        # open days strictly after due, up to and including end
        if end < due:
            return 0
        cnt = 0
        cur = due + timedelta(days=1)
        while cur <= end:
            if is_open(cur):
                cnt += 1
            cur += timedelta(days=1)
        return cnt

    results = []
    # for suspensions: collect (member, checkin_date, overdue_days) in order of checkin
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
        raw_due = borrowed + timedelta(days=days - 1)
        due = next_open_day_on_or_after(raw_due)

        renewals = 0
        for req in requests:
            if req > due:
                continue  # made after due date applies at that time
            if renewals >= max_renewals:
                continue
            if reserved is not None and reserved < req:
                continue
            # grant
            raw_new_due = req + timedelta(days=renewal_days - 1)
            new_due = next_open_day_on_or_after(raw_new_due)
            if new_due < due:
                new_due = due
            due = new_due
            renewals += 1

        # determine check-in date
        if returned is not None:
            checkin = next_open_day_on_or_after(returned)
            end_date = checkin
        else:
            end_date = today
            checkin = None

        overdue = count_open_days_after_due_up_to(due, end_date)
        if overdue <= grace:
            overdue = 0

        results.append({"due": due.isoformat(), "renewals": renewals, "overdue": overdue})

        if returned is not None and overdue > 0:
            checkins.append((member, checkin, overdue, idx))

    # compute suspensions
    # sort checkins by checkin date (order in which checked in), then by original order maybe
    checkins.sort(key=lambda x: (x[1], x[3]))

    member_last_end = {}  # member -> last suspension end date
    for member, checkin, overdue, idx in checkins:
        start = checkin + timedelta(days=1)
        if member in member_last_end and member_last_end[member] >= start:
            start = member_last_end[member] + timedelta(days=1)
        end = start + timedelta(days=overdue - 1)
        member_last_end[member] = end

    suspended_list = [{"member": m, "until": d.isoformat()} for m, d in member_last_end.items()]
    suspended_list.sort(key=lambda x: (x["until"], x["member"]))
    suspended_list.reverse() if False else None
    # need latest until first, alphabetical for ties
    suspended_list.sort(key=lambda x: (-date.fromisoformat(x["until"]).toordinal(), x["member"]))

    return {"loans": results, "suspended": suspended_list}
