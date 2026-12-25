import json
from datetime import datetime, timedelta
from collections import defaultdict

def solve(data):
    today = datetime.strptime(data["today"], "%Y-%m-%d").date()
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])
    closed_dates = set(datetime.strptime(d, "%Y-%m-%d").date() for d in data["closed_dates"])
    open_dates = set(datetime.strptime(d, "%Y-%m-%d").date() for d in data["open_dates"])
    kinds = data["kinds"]
    loans = data["loans"]
    
    def is_open(date):
        """Check if library is open on a given date."""
        if date in open_dates:
            return True
        if date in closed_dates:
            return False
        return date.weekday() + 1 not in closed_weekdays
    
    def next_open_day(date):
        """Get the next open day from date (inclusive)."""
        while not is_open(date):
            date += timedelta(days=1)
        return date
    
    def add_days(start_date, num_days):
        """Add calendar days and return the date."""
        return start_date + timedelta(days=num_days - 1)
    
    def count_open_days(start, end):
        """Count open days from start to end (inclusive)."""
        count = 0
        current = start
        while current <= end:
            if is_open(current):
                count += 1
            current += timedelta(days=1)
        return count
    
    # Process each loan
    loan_results = []
    member_suspensions = defaultdict(list)
    
    for loan in loans:
        member = loan["member"]
        kind = loan["kind"]
        borrowed = datetime.strptime(loan["borrowed"], "%Y-%m-%d").date()
        requests = sorted([datetime.strptime(r, "%Y-%m-%d").date() for r in loan["requests"]])
        reserved = datetime.strptime(loan["reserved"], "%Y-%m-%d").date() if loan["reserved"] else None
        returned = datetime.strptime(loan["returned"], "%Y-%m-%d").date() if loan["returned"] else None
        
        kind_info = kinds[kind]
        loan_days = kind_info["days"]
        renewal_days = kind_info["renewal_days"]
        max_renewals = kind_info["max_renewals"]
        
        # Calculate initial due date
        due_date = add_days(borrowed, loan_days)
        due_date = next_open_day(due_date)
        
        # Process renewal requests
        renewals_granted = 0
        for request_date in requests:
            # Check if request is after current due date
            if request_date > due_date:
                continue
            
            # Check if max renewals reached
            if renewals_granted >= max_renewals:
                continue
            
            # Check if item was reserved before this request
            if reserved and reserved < request_date:
                continue
            
            # Grant renewal
            renewals_granted += 1
            new_due = add_days(request_date, renewal_days)
            new_due = next_open_day(new_due)
            due_date = max(due_date, new_due)
        
        # Calculate overdue days
        check_in_date = returned if returned else today
        check_in_date = next_open_day(check_in_date)
        
        overdue_days = 0
        if check_in_date > due_date:
            first_overdue = due_date + timedelta(days=1)
            overdue_days = count_open_days(first_overdue, check_in_date)
        
        # Apply grace period
        if overdue_days <= grace:
            overdue_days = 0
        
        # Record suspension if item was returned with overdue days
        if returned and overdue_days > 0:
            suspension_start = next_open_day(returned) + timedelta(days=1)
            suspension_end = suspension_start + timedelta(days=overdue_days - 1)
            member_suspensions[member].append((returned, suspension_start, suspension_end))
        
        loan_results.append({
            "due": due_date.strftime("%Y-%m-%d"),
            "renewals": renewals_granted,
            "overdue": overdue_days
        })
    
    # Calculate final suspension periods for each member
    suspended_output = []
    for member in sorted(member_suspensions.keys()):
        suspensions = sorted(member_suspensions[member], key=lambda x: x[1])
        
        final_start = None
        final_end = None
        
        for check_in_date, susp_start, susp_end in suspensions:
            if final_end is None:
                final_start = susp_start
                final_end = susp_end
            else:
                # Check if suspensions overlap or are adjacent
                if susp_start <= final_end + timedelta(days=1):
                    final_end = final_end + (susp_end - susp_start) + timedelta(days=1)
                else:
                    final_start = susp_start
                    final_end = susp_end
        
        if final_end:
            suspended_output.append({
                "member": member,
                "until": final_end.strftime("%Y-%m-%d")
            })
    
    # Sort suspended output: latest until first, then alphabetically by member
    suspended_output.sort(key=lambda x: (-datetime.strptime(x["until"], "%Y-%m-%d").toordinal(), x["member"]))
    
    return {
        "loans": loan_results,
        "suspended": suspended_output
    }
