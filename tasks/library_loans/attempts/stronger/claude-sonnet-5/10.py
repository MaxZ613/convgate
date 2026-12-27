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

    def next_open_on_or_after(d):
        while not is_open(d):
            d += timedelta(days=1)
        return d

    def add_days_period(start, length):
        # last day of period starting at start with 'length' days total
        return start + timedelta(days=length - 1)

    def count_open_days_between_exclusive_inclusive(start_exclusive, end_inclusive):
        # open days strictly after start_exclusive, up to and including end_inclusive
        if end_inclusive < start_exclusive:
            return 0
        cnt = 0
        d = start_exclusive + timedelta(days=1)
        while d <= end_inclusive:
            if is_open(d):
                cnt += 1
            d += timedelta(days=1)
        return cnt

    results = []
    # for suspensions: member -> list of (checkin_date, overdue_days) in order of checkin
    member_checkins = {}

    for loan in loans_in:
        member = loan["member"]
        kind = loan["kind"]
        borrowed = date.fromisoformat(loan["borrowed"])
        requests = sorted(date.fromisoformat(r) for r in loan["requests"])
        reserved = date.fromisoformat(loan["reserved"]) if loan["reserved"] else None
        returned = date.fromisoformat(loan["returned"]) if loan["returned"] else None

        k = kinds[kind]
        days = k["days"]
        renewal_days = k["renewal_days"]
        max_renewals = k["max_renewals"]

        # initial due date
        last_day = add_days_period(borrowed, days)
        due = next_open_on_or_after(last_day)

        renewals = 0

        for req in requests:
            # check if req is after due date that applies at that time -> refused
            if req > due:
                continue
            if renewals >= max_renewals:
                continue
            if reserved is not None and reserved < req:
                continue
            # grant renewal
            new_last = add_days_period(req, renewal_days)
            new_due = next_open_on_or_after(new_last)
            if new_due < due:
                new_due = due
            due = new_due
            renewals += 1

        # determine check-in date
        if returned is not None:
            checkin = next_open_on_or_after(returned)
        else:
            checkin = None

        if checkin is not None:
            end_for_overdue = checkin
        else:
            end_for_overdue = today

        overdue_days = count_open_days_between_exclusive_inclusive(due, end_for_overdue)
        if overdue_days <= grace:
            overdue_days_final = 0
        else:
            overdue_days_final = overdue_days

        results.append({
            "due": due.isoformat(),
            "renewals": renewals,
            "overdue": overdue_days_final
        })

        if checkin is not None and overdue_days_final > 0:
            member_checkins.setdefault(member, []).append((checkin, overdue_days_final))

    # compute suspensions
    suspended_list = []
    for member, items in member_checkins.items():
        items.sort(key=lambda x: x[0])
        current_end = None  # last day of current running suspension
        for checkin, odays in items:
            start = checkin + timedelta(days=1)
            if current_end is not None and current_end >= start:
                start = current_end + timedelta(days=1)
            end = start + timedelta(days=odays - 1)
            current_end = end
        suspended_list.append((member, current_end))

    suspended_list.sort(key=lambda x: (-(x[1].toordinal()), x[0]))

    suspended_out = [{"member": m, "until": u.isoformat()} for m, u in suspended_list]

    return {"loans": results, "suspended": suspended_out}
