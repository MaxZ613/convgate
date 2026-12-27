def solve(data):
    from datetime import date, timedelta
    
    today = date.fromisoformat(data["today"])
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])  # 1=Mon, 7=Sun
    closed_dates = set(date.fromisoformat(d) for d in data["closed_dates"])
    open_dates = set(date.fromisoformat(d) for d in data["open_dates"])
    kinds = data["kinds"]
    loans = data["loans"]
    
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
    
    def count_open_days_after_due_up_to(due, end_date):
        """Count open days strictly after due, up to and including end_date."""
        count = 0
        d = due + timedelta(days=1)
        while d <= end_date:
            if is_open(d):
                count += 1
            d += timedelta(days=1)
        return count
    
    loan_results = []
    # For suspensions: list of (checkin_date, member, overdue_days)
    checkins = []
    
    for loan in loans:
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
        raw_due = borrowed + timedelta(days=loan_days - 1)
        due = next_open(raw_due)
        
        renewals_granted = 0
        
        for req in requests:
            # Check if request is after current due date
            if req > due:
                continue  # refused
            # Check max renewals
            if renewals_granted >= max_renewals:
                continue  # refused
            # Check reservation: reserved must be on an earlier day than request
            if reserved is not None and reserved < req:
                continue  # refused
            # Grant renewal
            renewals_granted += 1
            new_raw_due = req + timedelta(days=renewal_days - 1)
            new_due = next_open(new_raw_due)
            if new_due > due:
                due = new_due
            # else keep current due (but renewal still counted)
        
        # Calculate check-in date
        if returned is not None:
            checkin = next_open(returned)
        else:
            checkin = None
        
        # Calculate overdue days
        if checkin is not None:
            overdue_count = count_open_days_after_due_up_to(due, checkin)
        else:
            overdue_count = count_open_days_after_due_up_to(due, today)
        
        # Apply grace
        if overdue_count <= grace:
            overdue_count = 0
        
        loan_results.append({"due": due.isoformat(), "renewals": renewals_granted, "overdue": overdue_count})
        
        # Record checkin for suspension calculation
        if checkin is not None and overdue_count > 0:
            checkins.append((checkin, member, overdue_count))
    
    # Sort checkins by checkin date
    checkins.sort(key=lambda x: x[0])
    
    # Calculate suspensions per member
    # member -> end of last suspension
    member_suspension_end = {}
    
    for checkin, member, overdue_days in checkins:
        suspension_start = checkin + timedelta(days=1)
        if member in member_suspension_end:
            prev_end = member_suspension_end[member]
            if prev_end >= suspension_start:
                suspension_start = prev_end + timedelta(days=1)
        suspension_end = suspension_start + timedelta(days=overdue_days - 1)
        member_suspension_end[member] = suspension_end
    
    # Build suspended list
    suspended = []
    for member, until in member_suspension_end.items():
        suspended.append({"member": member, "until": until.isoformat()})
    
    # Sort: latest until first, then alphabetical
    suspended.sort(key=lambda x: (-date.fromisoformat(x["until"]).toordinal(), x["member"]))
    
    return {"loans": loan_results, "suspended": suspended}
