def solve(data):
    from datetime import date, timedelta

    def parse(s):
        y, m, d = map(int, s.split("-"))
        return date(y, m, d)

    today = parse(data["today"])
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])
    closed_dates = set(parse(s) for s in data["closed_dates"])
    open_dates = set(parse(s) for s in data["open_dates"])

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
            d += timedelta(days=1)
        return d

    def add_days_period(start, length):
        # period length days, first day is start, last day is start+length-1
        return start + timedelta(days=length - 1)

    def open_days_between_exclusive_inclusive(due, end):
        # open days after due, up to and including end
        # if end <= due, 0
        count = 0
        d = due + timedelta(days=1)
        while d <= end:
            if is_open(d):
                count += 1
            d += timedelta(days=1)
        return count

    kinds = data["kinds"]

    loans_out = []
    # suspensions per member: list of (checkin_date, overdue_days) in order of checkin
    member_checkins = {}

    for loan in data["loans"]:
        kind = kinds[loan["kind"]]
        days = kind["days"]
        renewal_days = kind["renewal_days"]
        max_renewals = kind["max_renewals"]

        borrowed = parse(loan["borrowed"])
        requests = sorted(parse(s) for s in loan["requests"])
        reserved = parse(loan["reserved"]) if loan["reserved"] else None
        returned = parse(loan["returned"]) if loan["returned"] else None

        # initial due date
        last_day = add_days_period(borrowed, days)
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
            renewals += 1
            new_last = add_days_period(req, renewal_days)
            new_due = next_open(new_last)
            if new_due > due:
                due = new_due
            # else keep due as is, but renewal still counted

        # overdue days
        if returned is not None:
            checkin = next_open(returned)
            overdue = open_days_between_exclusive_inclusive(due, checkin)
            if overdue <= grace:
                overdue = 0
            if overdue > 0:
                member = loan["member"]
                member_checkins.setdefault(member, []).append((checkin, overdue))
        else:
            overdue = open_days_between_exclusive_inclusive(due, today)
            if overdue <= grace:
                overdue = 0

        loans_out.append({
            "due": due.isoformat(),
            "renewals": renewals,
            "overdue": overdue
        })

    # compute suspensions
    suspended_list = []
    for member, checkins in member_checkins.items():
        checkins.sort(key=lambda x: x[0])
        current_end = None
        for checkin, overdue in checkins:
            start = checkin + timedelta(days=1)
            if current_end is not None and current_end >= start:
                start = current_end + timedelta(days=1)
            end = start + timedelta(days=overdue - 1)
            current_end = end
        suspended_list.append((member, current_end))

    suspended_list.sort(key=lambda x: (-(x[1].toordinal()), x[0]))

    suspended_out = [{"member": m, "until": u.isoformat()} for m, u in suspended_list]

    return {"loans": loans_out, "suspended": suspended_out}
