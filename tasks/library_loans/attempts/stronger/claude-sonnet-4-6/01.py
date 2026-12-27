def solve(data):
    from datetime import date, timedelta
    
    today_str = data["today"]
    today = date.fromisoformat(today_str)
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])  # 1=Mon, 7=Sun
    closed_dates = set(date.fromisoformat(d) for d in data["closed_dates"])
    open_dates = set(date.fromisoformat(d) for d in data["open_dates"])
    kinds = data["kinds"]
    loans_input = data["loans"]
    
    def is_open(d):
        if d in open_dates:
            return True
        if d in closed_dates:
            return False
        # weekday: Monday=0 in Python, so +1 for 1=Monday
        if (d.weekday() + 1) in closed_weekdays:
            return False
        return True
    
    def next_open(d):
        """Next open day on or after d"""
        while not is_open(d):
            d += timedelta(days=1)
        return d
    
    def next_open_after(d):
        """Next open day strictly after d"""
        d += timedelta(days=1)
        return next_open(d)
    
    def count_open_days_after_due_to(due, end_day):
        """Count open days strictly after due, up to and including end_day"""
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
    checkin_events = []
    
    for loan in loans_input:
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
        
        # Initial due date: borrowed is day 1, so last day is borrowed + loan_days - 1
        raw_due = borrowed + timedelta(days=loan_days - 1)
        due = next_open(raw_due) if not is_open(raw_due) else raw_due
        
        renewals_granted = 0
        
        for req in requests:
            # Check if request is after current due date
            if req > due:
                continue
            # Check max renewals
            if renewals_granted >= max_renewals:
                continue
            # Check reservation: reserved must be strictly before request to block
            if reserved is not None and reserved < req:
                continue
            # Grant renewal
            renewals_granted += 1
            new_raw_due = req + timedelta(days=renewal_days - 1)
            new_due = next_open(new_raw_due) if not is_open(new_raw_due) else new_raw_due
            if new_due > due:
                due = new_due
        
        # Compute check-in day
        if returned is not None:
            checkin = next_open(returned)
        else:
            checkin = None
        
        # Compute overdue days
        end_day = checkin if checkin is not None else today
        overdue = count_open_days_after_due_to(due, end_day)
        
        # Apply grace
        if overdue <= grace:
            overdue = 0
        
        loan_results.append({"due": due.isoformat(), "renewals": renewals_granted, "overdue": overdue})
        
        # Record checkin event for suspension if returned
        if checkin is not None and overdue > 0:
            checkin_events.append((checkin, member, overdue))
    
    # Sort checkin events by checkin day
    checkin_events.sort(key=lambda x: x[0])
    
    # Build suspensions per member
    member_until = {}  # member -> last suspension end date
    
    for checkin, member, overdue_days in checkin_events:
        # Suspension starts day after checkin, unless earlier suspension still running
        susp_start = checkin + timedelta(days=1)
        if member in member_until:
            prev_end = member_until[member]
            if prev_end >= susp_start - timedelta(days=1):
                susp_start = prev_end + timedelta(days=1)
        susp_end = susp_start + timedelta(days=overdue_days - 1)
        member_until[member] = susp_end
    
    # Build suspended list
    suspended = []
    for member, until in member_until.items():
        suspended.append({"member": member, "until": until.isoformat()})
    
    # Sort: latest until first, then alphabetical
    suspended.sort(key=lambda x: (-date.fromisoformat(x["until"]).toordinal(), x["member"]))
    
    return {"loans": loan_results, "suspended": suspended}
