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
        # weekday(): 0=Mon, 6=Sun -> convert to 1-7
        wd = d.weekday() + 1
        if wd in closed_weekdays:
            return False
        return True
    
    def next_open(d):
        """Next open day on or after d"""
        while not is_open(d):
            d += timedelta(days=1)
        return d
    
    def next_open_after(d):
        """Next open day strictly after d"""
        return next_open(d + timedelta(days=1))
    
    def count_open_days_after_due_to(due_date, end_date):
        """Count open days strictly after due_date, up to and including end_date"""
        if end_date <= due_date:
            return 0
        count = 0
        d = due_date + timedelta(days=1)
        while d <= end_date:
            if is_open(d):
                count += 1
            d += timedelta(days=1)
        return count
    
    loan_results = []
    # For suspensions: list of (checkin_date, member, overdue_days)
    suspension_events = []
    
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
        
        # Initial due date: borrowed is day 1, so due = borrowed + days - 1
        initial_due_raw = borrowed + timedelta(days=loan_days - 1)
        if is_open(initial_due_raw):
            due = initial_due_raw
        else:
            due = next_open_after(initial_due_raw)
        
        renewals_granted = 0
        
        for req in requests:
            # Check if request is after due date
            if req > due:
                continue  # refused
            # Check max renewals
            if renewals_granted >= max_renewals:
                continue  # refused
            # Check reservation: reserved on earlier day than request
            if reserved is not None and reserved < req:
                continue  # refused
            # Grant renewal
            renewals_granted += 1
            new_due_raw = req + timedelta(days=renewal_days - 1)
            if is_open(new_due_raw):
                new_due = new_due_raw
            else:
                new_due = next_open_after(new_due_raw)
            if new_due > due:
                due = new_due
            # else keep existing due date
        
        # Calculate check-in date
        if returned is not None:
            checkin = returned if is_open(returned) else next_open_after(returned)
            overdue_end = checkin
        else:
            overdue_end = today
        
        # Overdue days: open days strictly after due, up to and including overdue_end
        overdue = count_open_days_after_due_to(due, overdue_end)
        
        if overdue <= grace:
            overdue = 0
        
        loan_results.append({"due": due.isoformat(), "renewals": renewals_granted, "overdue": overdue})
        
        # Suspension event only if returned and overdue > 0
        if returned is not None and overdue > 0:
            suspension_events.append((checkin, member, overdue))
    
    # Sort suspension events by checkin date
    suspension_events.sort(key=lambda x: x[0])
    
    # Calculate suspensions per member
    member_suspension_end = {}  # member -> last suspension end date
    
    for checkin, member, overdue_days in suspension_events:
        # First day of suspension is day after checkin
        start = checkin + timedelta(days=1)
        # If member already has a running suspension
        if member in member_suspension_end and member_suspension_end[member] >= start:
            start = member_suspension_end[member] + timedelta(days=1)
        end = start + timedelta(days=overdue_days - 1)
        member_suspension_end[member] = end
    
    # Build suspended list
    suspended = []
    for member, until in member_suspension_end.items():
        suspended.append({"member": member, "until": until.isoformat()})
    
    # Sort: latest until first, then alphabetical
    suspended.sort(key=lambda x: (-x["until"].replace("-", ""), x["member"]))
    # Better sort:
    suspended.sort(key=lambda x: (x["until"], x["member"]))
    suspended.sort(key=lambda x: x["until"], reverse=True)
    # Re-sort properly
    suspended = sorted(member_suspension_end.items(), key=lambda x: (-x[1].toordinal(), x[0]))
    suspended = [{"member": m, "until": u.isoformat()} for m, u in suspended]
    
    return {"loans": loan_results, "suspended": suspended}
