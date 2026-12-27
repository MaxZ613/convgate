from datetime import date, timedelta
import json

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
        # if d is open, return d, else find next open day after d
        while not is_open(d):
            d = d + timedelta(days=1)
        return d

    def next_open_after(d):
        d = d + timedelta(days=1)
        return next_open(d)

    def add_days(d, n):
        return d + timedelta(days=n)

    results = []
    # member -> list of (checkin_date, overdue_days) to process for suspensions
    member_checkins = []  # (checkin_date, member, overdue_days)

    for loan in loans_in:
        kind = loan["kind"]
        kind_info = kinds[kind]
        days = kind_info["days"]
        renewal_days = kind_info["renewal_days"]
        max_renewals = kind_info["max_renewals"]

        borrowed = date.fromisoformat(loan["borrowed"])
        requests = sorted(date.fromisoformat(r) for r in loan["requests"])
        reserved = date.fromisoformat(loan["reserved"]) if loan["reserved"] else None
        returned = date.fromisoformat(loan["returned"]) if loan["returned"] else None

        # initial due date
        raw_due = add_days(borrowed, days)
        due = next_open(raw_due)

        renewals = 0

        for req in requests:
            if req > due:
                continue
            if renewals >= max_renewals:
                continue
            if reserved is not None and reserved < req:
                continue
            # grant
            raw_new_due = add_days(req, renewal_days)
            new_due = next_open(raw_new_due)
            if new_due < due:
                new_due = due
            due = new_due
            renewals += 1

        # checkin date
        if returned is not None:
            checkin = next_open(returned) if not is_open(returned) else returned
            # overdue days: open days after due, up to and including checkin
            overdue_days = 0
            if checkin > due:
                d = due + timedelta(days=1)
                while d <= checkin:
                    if is_open(d):
                        overdue_days += 1
                    d += timedelta(days=1)
            overdue = overdue_days
            if overdue <= grace:
                overdue = 0
            if overdue > 0:
                member_checkins.append((checkin, loan["member"], overdue))
        else:
            # still out: overdue up to today
            overdue_days = 0
            if today > due:
                d = due + timedelta(days=1)
                while d <= today:
                    if is_open(d):
                        overdue_days += 1
                    d += timedelta(days=1)
            overdue = overdue_days
            if overdue <= grace:
                overdue = 0

        results.append({
            "due": due.isoformat(),
            "renewals": renewals,
            "overdue": overdue
        })

    # Now compute suspensions
    # group by member, sort by checkin date
    from collections import defaultdict
    by_member = defaultdict(list)
    for checkin, member, overdue in member_checkins:
        by_member[member].append((checkin, overdue))

    suspended_list = []
    for member, items in by_member.items():
        items.sort(key=lambda x: x[0])
        current_end = None  # last day of current running suspension
        for checkin, overdue in items:
            susp_start = checkin + timedelta(days=1)
            if current_end is not None and current_end >= susp_start:
                susp_start = current_end + timedelta(days=1)
            susp_end = susp_start + timedelta(days=overdue - 1)
            current_end = susp_end
        if current_end is not None:
            suspended_list.append((member, current_end))

    suspended_list.sort(key=lambda x: (-_date_ord(x[1]), x[0]))

    suspended_out = [{"member": m, "until": u.isoformat()} for m, u in suspended_list]

    return {"loans": results, "suspended": suspended_out}


def _date_ord(d):
    return d.toordinal()
