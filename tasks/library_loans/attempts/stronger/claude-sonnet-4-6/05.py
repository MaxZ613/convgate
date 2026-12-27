def solve(data):
    from datetime import date, timedelta
    
    today = date.fromisoformat(data["today"])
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
        # weekday(): 0=Mon, 6=Sun -> convert to 1-7
        wd = d.weekday() + 1
        if wd in closed_weekdays:
            return False
        return True
    
    def next_open(d):
        # Returns d if open, else next open day after d
        while not is_open(d):
            d += timedelta(days=1)
        return d
    
    def count_open_days_after_due_to(due, end):
        # Count open days strictly after due, up to and including end
        count = 0
        d = due + timedelta(days=1)
        while d <= end:
            if is_open(d):
                count += 1
            d += timedelta(days=1)
        return count
    
    loan_results = []
    # For suspensions: list of (checkin_date, member, overdue_days)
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
        
        # Initial due date: borrowed is day 1, so due = borrowed + days - 1
        raw_due = borrowed + timedelta(days=loan_days - 1)
        due = next_open(raw_due)
        
        renewals_granted = 0
        
        for req in requests:
            # Check if request is after current due date
            if req > due:
                continue
            # Check max renewals
            if renewals_granted >= max_renewals:
                continue
            # Check reservation: reserved must be strictly before request
            if reserved is not None and reserved < req:
                continue
            # Grant renewal
            renewals_granted += 1
            new_raw_due = req + timedelta(days=renewal_days - 1)
            new_due = next_open(new_raw_due)
            if new_due > due:
                due = new_due
            # else keep existing due (but renewal still counted)
        
        # Compute check-in date
        if returned is not None:
            checkin = next_open(returned)
        else:
            checkin = today
        
        # Overdue days: open days strictly after due, up to checkin (or today)
        end_day = checkin  # for returned items; for still-out, checkin = today
        overdue = count_open_days_after_due_to(due, end_day)
        
        if overdue <= grace:
            overdue = 0
        
        loan_results.append({"due": due.isoformat(), "renewals": renewals_granted, "overdue": overdue})
        
        # Only returned items can cause suspension
        if returned is not None and overdue > 0:
            checkins.append((checkin, member, overdue))
    
    # Sort checkins by checkin date
    checkins.sort(key=lambda x: x[0])
    
    # Process suspensions
    member_suspension_end = {}  # member -> last suspension end date
    
    for checkin, member, overdue_days in checkins:
        start = checkin + timedelta(days=1)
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
    # Actually sort by date descending then name ascending
    suspended.sort(key=lambda x: (x["until"], x["member"]))
    suspended.sort(key=lambda x: x["until"], reverse=True)
    # Stable sort: first by name, then by until descending
    suspended = sorted(suspended, key=lambda x: (-int(x["until"].replace("-","")), x["member"]))
    
    return {"loans": loan_results, "suspended": suspended}
