from datetime import date, timedelta


def parse_date(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def fmt_date(d):
    return d.strftime("%Y-%m-%d")


def solve(data):
    today = parse_date(data["today"])
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])
    closed_dates = set(parse_date(s) for s in data["closed_dates"])
    open_dates = set(parse_date(s) for s in data["open_dates"])
    kinds = data["kinds"]
    loans_in = data["loans"]

    def is_open(d):
        if d in open_dates:
            return True
        if d in closed_dates:
            return False
        # weekday: Monday=1..Sunday=7
        wd = d.isoweekday()
        if wd in closed_weekdays:
            return False
        return True

    def next_open_day(d):
        # if d is open, return d; else find next open day after d
        cur = d
        while not is_open(cur):
            cur += timedelta(days=1)
        return cur

    def add_days_open(d, days):
        # d + days calendar days, then adjust to next open day if needed
        target = d + timedelta(days=days)
        return next_open_day(target)

    def open_days_count(start_exclusive, end_inclusive):
        # count open days strictly after start_exclusive, up to and including end_inclusive
        if end_inclusive < start_exclusive:
            return 0
        count = 0
        cur = start_exclusive + timedelta(days=1)
        while cur <= end_inclusive:
            if is_open(cur):
                count += 1
            cur += timedelta(days=1)
        return count

    results = []
    # member -> list of (checkin_date, overdue_days) in order of checkin
    member_checkins = []  # list of (member, checkin_date, overdue_days)

    for loan in loans_in:
        member = loan["member"]
        kind = loan["kind"]
        borrowed = parse_date(loan["borrowed"])
        requests = sorted(parse_date(s) for s in loan["requests"])
        reserved = parse_date(loan["reserved"]) if loan["reserved"] else None
        returned = parse_date(loan["returned"]) if loan["returned"] else None

        kind_info = kinds[kind]
        days = kind_info["days"]
        renewal_days = kind_info["renewal_days"]
        max_renewals = kind_info["max_renewals"]

        # initial due date
        due = add_days_open(borrowed, days)
        renewals_count = 0

        for req in requests:
            if req > due:
                continue  # made after due date
            if renewals_count >= max_renewals:
                continue
            if reserved is not None and reserved < req:
                continue  # reserved on earlier day than request
            # grant renewal
            new_due = add_days_open(req, renewal_days)
            if new_due < due:
                new_due = due
            due = new_due
            renewals_count += 1

        # determine check-in date / overdue days
        if returned is not None:
            checkin = next_open_day(returned)
            overdue_days = open_days_count(due, checkin)
            if overdue_days <= grace:
                overdue_days = 0
            member_checkins.append((member, checkin, overdue_days))
        else:
            overdue_days = open_days_count(due, today)
            if overdue_days <= grace:
                overdue_days = 0

        results.append({
            "due": fmt_date(due),
            "renewals": renewals_count,
            "overdue": overdue_days
        })

    # process suspensions per member, in order of checkin date
    # group by member
    from collections import defaultdict
    by_member = defaultdict(list)
    for member, checkin, overdue_days in member_checkins:
        by_member[member].append((checkin, overdue_days))

    suspended_until = {}

    for member, items in by_member.items():
        items.sort(key=lambda x: x[0])
        current_end = None  # last day of current running suspension chain
        for checkin, overdue_days in items:
            if overdue_days <= 0:
                continue
            start = checkin + timedelta(days=1)
            if current_end is not None and current_end >= start:
                start = current_end + timedelta(days=1)
            end = start + timedelta(days=overdue_days - 1)
            current_end = end
            suspended_until[member] = end

    suspended_list = [{"member": m, "until": fmt_date(d)} for m, d in suspended_until.items()]
    suspended_list.sort(key=lambda x: (-parse_date(x["until"]).toordinal(), x["member"]))

    return {"loans": results, "suspended": suspended_list}
