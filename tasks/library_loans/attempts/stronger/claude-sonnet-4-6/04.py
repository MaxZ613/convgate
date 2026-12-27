def solve(data):
    from datetime import date, timedelta
    
    today_str = data["today"]
    today = date.fromisoformat(today_str)
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])  # 1=Mon, 7=Sun
    closed_dates = set(date.fromisoformat(d) for d in data["closed_dates"])
    open_dates = set(date.fromisoformat(d) for d in data["open_dates"])
    kinds = data["kinds"]
    loans_data = data["loans"]
    
    def is_open(d):
        if d in open_dates:
            return True
        if d in closed_dates:
            return False
        # weekday: Monday=0 in Python, but problem uses 1=Monday, 7=Sunday
        wd = d.isoweekday()  # 1=Mon, 7=Sun
        if wd in closed_weekdays:
            return False
        return True
    
    def next_open(d):
        """Return d if open, else next open day after d."""
        while not is_open(d):
            d += timedelta(days=1)
        return d
    
    def count_open_days_after_due_to(due, end_day):
        """Count open days strictly after due, up to and including end_day."""
        if end_day <= due:
            return 0
        count = 0
        d = due + timedelta(days=1)
        while d <= end_day:
            if is_open(d):
                count += 1
            d += timedelta(days=1)
        return count
    
    loan_results = []
    # For suspensions: list of (checkin_day, member, overdue_days)
    checkins = []
    
    for loan in loans_data:
        member = loan["member"]
        kind = loan["kind"]
        borrowed = date.fromisoformat(loan["borrowed"])
        requests = sorted(date.fromisoformat(r) for r in loan["requests"])
        reserved = date.fromisoformat(loan["reserved"]) if loan["reserved"] else None
        returned = date.fromisoformat(loan["returned"]) if loan["returned"] else None
        
        kinfo = kinds[kind]
        loan_days = kinfo["days"]
        renewal_days = kinfo["renewal_days"]
        max_renewals = kinfo["max_renewals"]
        
        # Initial due date: borrowed is day 1, so due = borrowed + loan_days - 1
        base_due = borrowed + timedelta(days=loan_days - 1)
        due = next_open(base_due)
        
        renewals_granted = 0
        
        for req in requests:
            # Check if request is after current due date
            if req > due:
                continue  # refused
            # Check max renewals
            if renewals_granted >= max_renewals:
                continue  # refused
            # Check reservation: reserved day must be strictly before request day
            if reserved is not None and reserved < req:
                continue  # refused
            # Grant renewal
            renewals_granted += 1
            new_due_base = req + timedelta(days=renewal_days - 1)
            new_due = next_open(new_due_base)
            if new_due > due:
                due = new_due
            # else keep existing due
        
        # Calculate overdue days
        if returned is not None:
            checkin = next_open(returned)
            overdue = count_open_days_after_due_to(due, checkin)
        else:
            checkin = None
            overdue = count_open_days_after_due_to(due, today)
        
        if overdue <= grace:
            overdue = 0
        
        loan_results.append({"due": due.isoformat(), "renewals": renewals_granted, "overdue": overdue})
        
        if returned is not None and overdue > 0:
            checkins.append((checkin, member, overdue))
    
    # Sort checkins by check-in day
    checkins.sort(key=lambda x: x[0])
    
    # Calculate suspensions
    member_until = {}  # member -> last day of suspension
    
    for checkin_day, member, overdue_days in checkins:
        start = checkin_day + timedelta(days=1)
        if member in member_until and member_until[member] >= start:
            start = member_until[member] + timedelta(days=1)
        end = start + timedelta(days=overdue_days - 1)
        member_until[member] = end
    
    # Build suspended list
    suspended = []
    for member, until in member_until.items():
        suspended.append({"member": member, "until": until.isoformat()})
    
    # Sort: latest until first, then alphabetical
    suspended.sort(key=lambda x: (-x["until"].replace("-", ""), x["member"]))
    # Actually sort by date descending then name ascending
    suspended.sort(key=lambda x: (x["until"], x["member"]))
    suspended.sort(key=lambda x: x["until"], reverse=True)
    # Redo properly
    suspended = sorted(member_until.items(), key=lambda x: (-x[1].toordinal(), x[0]))
    suspended = [{"member": m, "until": u.isoformat()} for m, u in suspended]
    
    return {"loans": loan_results, "suspended": suspended}
