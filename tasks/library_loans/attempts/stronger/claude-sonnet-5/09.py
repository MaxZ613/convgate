from datetime import date, timedelta
import json


def parse_date(s):
    y, m, d = map(int, s.split("-"))
    return date(y, m, d)


def fmt_date(d):
    return d.isoformat()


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
        if d.isoweekday() in closed_weekdays:
            return False
        return True

    def next_open_day(d):
        # if d is open, return d; else find next open day after d
        cur = d
        while not is_open(cur):
            cur += timedelta(days=1)
        return cur

    def next_open_day_strict_after(d):
        cur = d + timedelta(days=1)
        while not is_open(cur):
            cur += timedelta(days=1)
        return cur

    def count_open_days_between(start_exclusive, end_inclusive):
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
    member_checkins = {}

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
        raw_due = borrowed + timedelta(days=days - 1)
        due = next_open_day(raw_due)

        renewals = 0

        for req in requests:
            # check conditions
            if req > due:
                continue
            if renewals >= max_renewals:
                continue
            if reserved is not None and reserved < req:
                continue
            # grant
            raw_new_due = req + timedelta(days=renewal_days - 1)
            new_due = next_open_day(raw_new_due)
            if new_due < due:
                new_due = due
            due = new_due
            renewals += 1

        # determine checkin date
        if returned is not None:
            if is_open(returned):
                checkin = returned
            else:
                checkin = next_open_day_strict_after(returned)
            overdue = count_open_days_between(due, checkin)
        else:
            checkin = None
            overdue = count_open_days_between(due, today)

        if overdue <= grace:
            overdue_final = 0
        else:
            overdue_final = overdue

        results.append({
            "due": fmt_date(due),
            "renewals": renewals,
            "overdue": overdue_final
        })

        if checkin is not None and overdue_final > 0:
            member_checkins.setdefault(member, []).append((checkin, overdue_final))

    # compute suspensions
    suspended_list = []
    for member, checkins in member_checkins.items():
        checkins.sort(key=lambda x: x[0])
        current_end = None  # last day of current running suspension
        for checkin_date, odays in checkins:
            start = checkin_date + timedelta(days=1)
            if current_end is not None and current_end >= start:
                start = current_end + timedelta(days=1)
            end = start + timedelta(days=odays - 1)
            current_end = end
        if current_end is not None:
            suspended_list.append((member, current_end))

    suspended_list.sort(key=lambda x: (-x[1].toordinal(), x[0]))
    suspended_out = [{"member": m, "until": fmt_date(u)} for m, u in suspended_list]

    return {"loans": results, "suspended": suspended_out}
