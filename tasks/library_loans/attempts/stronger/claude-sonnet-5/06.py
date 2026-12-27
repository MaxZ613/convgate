from datetime import date, timedelta


def parse(s):
    return date.fromisoformat(s)


def fmt(d):
    return d.isoformat()


def solve(data):
    today = parse(data["today"])
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])
    closed_dates = set(parse(s) for s in data["closed_dates"])
    open_dates = set(parse(s) for s in data["open_dates"])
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
        # if d is open, return d, else find next open day after
        while not is_open(d):
            d += timedelta(days=1)
        return d

    def add_period_due(start, period_days):
        # start is first day of period, period lasts period_days, last day is start + period_days - 1
        last = start + timedelta(days=period_days - 1)
        return next_open(last)

    def count_open_days_between(start_exclusive, end_inclusive):
        # count open days strictly after start_exclusive up to and including end_inclusive
        if end_inclusive < start_exclusive:
            return 0
        count = 0
        d = start_exclusive + timedelta(days=1)
        while d <= end_inclusive:
            if is_open(d):
                count += 1
            d += timedelta(days=1)
        return count

    results = []
    # for suspensions: list of (member, checkin_date, overdue_days) in order of checkin
    suspension_events = []

    for idx, loan in enumerate(loans_in):
        member = loan["member"]
        kind = loan["kind"]
        borrowed = parse(loan["borrowed"])
        requests = sorted(parse(s) for s in loan["requests"])
        reserved = parse(loan["reserved"]) if loan["reserved"] else None
        returned = parse(loan["returned"]) if loan["returned"] else None

        kind_info = kinds[kind]
        days = kind_info["days"]
        renewal_days = kind_info["renewal_days"]
        max_renewals = kind_info["max_renewals"]

        due = add_period_due(borrowed, days)
        renewals = 0

        for req in requests:
            if req > due:
                continue
            if renewals >= max_renewals:
                continue
            if reserved is not None and reserved < req:
                continue
            # grant
            new_due = add_period_due(req, renewal_days)
            if new_due < due:
                new_due = due
            due = new_due
            renewals += 1

        # determine check-in date
        if returned is not None:
            checkin = next_open(returned)
            overdue_days = count_open_days_between(due, checkin)
        else:
            checkin = None
            overdue_days = count_open_days_between(due, today)

        if overdue_days <= grace:
            overdue_days_final = 0
        else:
            overdue_days_final = overdue_days

        results.append({
            "due": fmt(due),
            "renewals": renewals,
            "overdue": overdue_days_final
        })

        if returned is not None and overdue_days_final > 0:
            suspension_events.append((checkin, idx, member, overdue_days_final))

    # process suspensions per member, in order of checkin date (then original order as tiebreak, though spec says "order in which checked in")
    # sort by checkin date, then by original loan index as a stable tiebreak
    suspension_events.sort(key=lambda x: (x[0], x[1]))

    member_until = {}  # member -> current last suspension end date

    for checkin, idx, member, overdue_days in suspension_events:
        start = checkin + timedelta(days=1)
        if member in member_until and member_until[member] >= start:
            start = member_until[member] + timedelta(days=1)
        end = start + timedelta(days=overdue_days - 1)
        member_until[member] = end

    suspended_list = [{"member": m, "until": fmt(u)} for m, u in member_until.items()]
    suspended_list.sort(key=lambda x: (-date.fromisoformat(x["until"]).toordinal(), x["member"]))

    return {
        "loans": results,
        "suspended": suspended_list
    }
