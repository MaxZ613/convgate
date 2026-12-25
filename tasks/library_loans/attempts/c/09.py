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
        """Get the next open day on or after the given date."""
        while not is_open(date):
            date += timedelta(days=1)
        return date
    
    def add_days(start_date, num_days):
        """Add calendar days and return the last day, adjusted to next open day if needed."""
        end_date = start_date + timedelta(days=num_days - 1)
        return next_open_day(end_date)
    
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
        
        # Calculate due date with renewals
        due_date = add_days(borrowed, kinds[kind]["days"])
        renewals_granted = 0
        
        for request_date in requests:
            # Check if request is after current due date
            if request_date > due_date:
                continue
            
            # Check if max renewals reached
            if renewals_granted >= kinds[kind]["max_renewals"]:
                continue
            
            # Check if reserved by someone else before this request
            if reserved and reserved < request_date:
                continue
            
            # Grant renewal
            renewals_granted += 1
            new_due = add_days(request_date, kinds[kind]["renewal_days"])
            due_date = max(due_date, new_due)
        
        # Calculate overdue days
        check_in_date = returned if returned else today
        if returned:
            check_in_date = next_open_day(returned)
        
        overdue_days = 0
        if check_in_date > due_date:
            overdue_days = count_open_days(due_date + timedelta(days=1), check_in_date)
        
        # Apply grace period
        if overdue_days <= grace:
            overdue_days = 0
        
        loan_results.append({
            "due": due_date.strftime("%Y-%m-%d"),
            "renewals": renewals_granted,
            "overdue": overdue_days
        })
        
        # Track suspensions for returned items with overdue days
        if returned and overdue_days > 0:
            check_in_date = next_open_day(returned)
            member_suspensions[member].append({
                "check_in": check_in_date,
                "overdue_days": overdue_days
            })
    
    # Calculate suspension periods
    member_suspension_end = {}
    for member in member_suspensions:
        suspensions = sorted(member_suspensions[member], key=lambda x: x["check_in"])
        current_suspension_end = None
        
        for suspension in suspensions:
            check_in = suspension["check_in"]
            overdue_days = suspension["overdue_days"]
            
            # Suspension starts day after check-in or after previous suspension ends
            if current_suspension_end and current_suspension_end >= check_in:
                suspension_start = current_suspension_end + timedelta(days=1)
            else:
                suspension_start = check_in + timedelta(days=1)
            
            suspension_end = suspension_start + timedelta(days=overdue_days - 1)
            current_suspension_end = suspension_end
        
        member_suspension_end[member] = current_suspension_end
    
    # Format suspended output
    suspended = []
    for member, until_date in member_suspension_end.items():
        suspended.append({
            "member": member,
            "until": until_date.strftime("%Y-%m-%d")
        })
    
    # Sort: latest until first, then alphabetically by member
    suspended.sort(key=lambda x: (-datetime.strptime(x["until"], "%Y-%m-%d").toordinal(), x["member"]))
    
    return {
        "loans": loan_results,
        "suspended": suspended
    }
