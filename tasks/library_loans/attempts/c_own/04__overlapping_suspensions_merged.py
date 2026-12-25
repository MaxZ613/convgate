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
        """Check if library is open on given date."""
        if date in open_dates:
            return True
        if date in closed_dates:
            return False
        if date.isoweekday() in closed_weekdays:
            return False
        return True
    
    def next_open_day(date):
        """Get the next open day on or after given date."""
        current = date
        while not is_open(current):
            current += timedelta(days=1)
        return current
    
    def add_days(start_date, num_days):
        """Add calendar days and return the resulting date."""
        return start_date + timedelta(days=num_days)
    
    def count_open_days(start_date, end_date):
        """Count open days from start_date to end_date inclusive."""
        count = 0
        current = start_date
        while current <= end_date:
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
        requests = [datetime.strptime(r, "%Y-%m-%d").date() for r in loan["requests"]]
        requests.sort()
        reserved = datetime.strptime(loan["reserved"], "%Y-%m-%d").date() if loan["reserved"] else None
        returned = datetime.strptime(loan["returned"], "%Y-%m-%d").date() if loan["returned"] else None
        
        kind_info = kinds[kind]
        loan_days = kind_info["days"]
        renewal_days = kind_info["renewal_days"]
        max_renewals = kind_info["max_renewals"]
        
        # Calculate initial due date
        due_date = add_days(borrowed, loan_days - 1)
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
            
            # Check if item was reserved before request
            if reserved and reserved < request_date:
                continue
            
            # Grant renewal
            renewals_granted += 1
            new_due = add_days(request_date, renewal_days - 1)
            new_due = next_open_day(new_due)
            due_date = max(due_date, new_due)
        
        # Calculate overdue days
        if returned:
            check_in_date = next_open_day(returned)
        else:
            check_in_date = today
        
        if check_in_date > due_date:
            overdue_days = count_open_days(add_days(due_date, 1), check_in_date)
        else:
            overdue_days = 0
        
        # Apply grace period
        if overdue_days <= grace:
            overdue_days = 0
        
        # Handle suspensions
        if returned and overdue_days > 0:
            suspension_start = add_days(next_open_day(returned), 1)
            suspension_end = add_days(suspension_start, overdue_days - 1)
            member_suspensions[member].append((returned, suspension_start, suspension_end))
        
        loan_results.append({
            "due": due_date.strftime("%Y-%m-%d"),
            "renewals": renewals_granted,
            "overdue": overdue_days
        })
    
    # Calculate final suspensions with overlaps
    final_suspensions = {}
    for member, suspensions_list in member_suspensions.items():
        # Sort by check-in date
        suspensions_list.sort(key=lambda x: x[0])
        
        current_suspension_end = None
        for check_in_date, susp_start, susp_end in suspensions_list:
            if current_suspension_end and susp_start <= add_days(current_suspension_end, 1):
                # Overlap or adjacent - extend
                current_suspension_end = max(current_suspension_end, susp_end)
            else:
                current_suspension_end = susp_end
        
        final_suspensions[member] = current_suspension_end
    
    # Sort suspended members: latest until first, then alphabetically
    suspended = []
    for member in sorted(final_suspensions.keys(), key=lambda m: (-final_suspensions[m].toordinal(), m)):
        suspended.append({
            "member": member,
            "until": final_suspensions[member].strftime("%Y-%m-%d")
        })
    
    return {
        "loans": loan_results,
        "suspended": suspended
    }
