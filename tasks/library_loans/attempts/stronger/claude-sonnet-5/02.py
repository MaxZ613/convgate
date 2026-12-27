from datetime import date, timedelta

def solve(data):
    today = date.fromisoformat(data["today"])
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])
    closed_dates = set(date.fromisoformat(d) for d in data["closed_dates"])
    open_dates = set(date.fromisoformat(d) for d in data["open_dates"])
    kinds = data["kinds"]

    def is_open(d):
        if d in open_dates:
            return True
        if d in closed_dates:
            return False
        if d.isoweekday() in closed_weekdays:
            return False
        return True

    def next_open_on_or_after(d):
        # if d is open, return d; else find next open day after d
        if is_open(d):
            return d
        cur = d
        while True:
            cur = cur + timedelta(days=1)
            if is_open(cur):
                return cur

    def open_days_after(start, end):
        # count open days strictly after start, up to and including end
        if end <= start:
            return 0
        count = 0
        cur = start + timedelta(days=1)
        while cur <= end:
            if is_open(cur):
                count += 1
            cur = cur + timedelta(days=1)
        return count

    loan_results = []
    # member -> list of (checkin_date, overdue_days) in order of checkin
    member_checkins = {}

    for loan in data["loans"]:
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
        raw_due = borrowed + timedelta(days=days)
        due = next_open_on_or_after(raw_due)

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
            raw_new_due = req + timedelta(days=renewal_days)
            new_due = next_open_on_or_after(raw_new_due)
            if new_due < due:
                new_due = due
            due = new_due
            renewals += 1

        # determine check-in date
        if returned is not None:
            checkin = next_open_on_or_after(returned)
            overdue = open_days_after(due, checkin)
        else:
            checkin = None
            overdue = open_days_after(due, today)

        if overdue <= grace:
            overdue_final = 0
        else:
            overdue_final = overdue

        loan_results.append({
            "due": due.isoformat(),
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
        for checkin_date, overdue_days in checkins:
            start = checkin_date + timedelta(days=1)
            if current_end is not None and start <= current_end:
                start = current_end + timedelta(days=1)
            end = start + timedelta(days=overdue_days - 1)
            current_end = end
        suspended_list.append({"member": member, "until": current_end.isoformat()})

    suspended_list.sort(key=lambda x: (-_ord(x["until"]), x["member"]))

    return {"loans": loan_results, "suspended": suspended_list}


def _ord(date_str):
    return date.fromisoformat(date_str).toordinal()
