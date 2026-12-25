from datetime import datetime, timedelta
from collections import defaultdict
import json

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
    member_checkouts = defaultdict(list)  # member -> list of (checkout_date, overdue_days)
    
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
        
        # Calculate due date
        due_date = add_days(borrowed, loan_days - 1)
        due_date = next_open_day(due_date)
        
        # Process renewal requests
        renewals_granted = 0
        for request_date in requests:
            if request_date > due_date:
                continue  # Request made after due date
            if renewals_granted >= max_renewals:
                continue  # Max renewals reached
            if reserved and reserved < request_date:
                continue  # Item reserved before request
            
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
        
        loan_results.append({
            "due": due_date.strftime("%Y-%m-%d"),
            "renewals": renewals_granted,
            "overdue": overdue_days
        })
        
        # Track for suspension
        if returned and overdue_days > 0:
            member_checkouts[member].append((returned, overdue_days))
    
    # Calculate suspensions
    member_suspensions = {}
    for member in member_checkouts:
        checkouts = sorted(member_checkouts[member], key=lambda x: x[0])
        suspension_end = None
        
        for checkout_date, overdue_days in checkouts:
            # First day of suspension is day after check-in
            check_in_date = next_open_day(checkout_date)
            suspension_start = add_days(check_in_date, 1)
            
            # If previous suspension extends into this day, start after it
            if suspension_end and suspension_start <= suspension_end:
                suspension_start = add_days(suspension_end, 1)
            
            # Suspension lasts for overdue_days calendar days
            suspension_end = add_days(suspension_start, overdue_days - 1)
            member_suspensions[member] = suspension_end
    
    # Format suspensions output
    suspended = [
        {"member": member, "until": until.strftime("%Y-%m-%d")}
        for member, until in member_suspensions.items()
    ]
    suspended.sort(key=lambda x: (-datetime.strptime(x["until"], "%Y-%m-%d").toordinal(), x["member"]))
    
    return {
        "loans": loan_results,
        "suspended": suspended
    }
