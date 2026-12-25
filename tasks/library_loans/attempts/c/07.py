from datetime import date, timedelta
from collections import defaultdict
import json

def solve(data):
    today = date.fromisoformat(data["today"])
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])
    closed_dates = set(data["closed_dates"])
    open_dates = set(data["open_dates"])
    kinds = data["kinds"]
    loans = data["loans"]
    
    def is_open(d):
        """Check if library is open on day d"""
        date_str = d.isoformat()
        if date_str in open_dates:
            return True
        if date_str in closed_dates:
            return False
        return d.weekday() + 1 not in closed_weekdays
    
    def next_open_day(d):
        """Return day d if open, otherwise next open day"""
        while not is_open(d):
            d += timedelta(days=1)
        return d
    
    def add_days(d, num_days):
        """Add num_days calendar days and return last day, adjusted to next open day if needed"""
        end = d + timedelta(days=num_days - 1)
        return next_open_day(end)
    
    def count_open_days(start, end):
        """Count open days from start to end inclusive"""
        count = 0
        d = start
        while d <= end:
            if is_open(d):
                count += 1
            d += timedelta(days=1)
        return count
    
    # Process each loan
    loan_results = []
    member_check_ins = defaultdict(list)  # member -> [(check_in_date, overdue_days), ...]
    
    for loan in loans:
        member = loan["member"]
        kind = loan["kind"]
        borrowed = date.fromisoformat(loan["borrowed"])
        requests = [date.fromisoformat(r) for r in loan["requests"]]
        requests.sort()
        reserved = date.fromisoformat(loan["reserved"]) if loan["reserved"] else None
        returned = date.fromisoformat(loan["returned"]) if loan["returned"] else None
        
        kind_info = kinds[kind]
        loan_days = kind_info["days"]
        renewal_days = kind_info["renewal_days"]
        max_renewals = kind_info["max_renewals"]
        
        # Calculate initial due date
        due_date = add_days(borrowed, loan_days)
        renewals_granted = 0
        
        # Process renewal requests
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
            due_date = max(due_date, new_due)
        
        # Calculate overdue days
        if returned:
            check_in_date = next_open_day(returned)
        else:
            check_in_date = today
        
        if check_in_date > due_date:
            overdue_days = count_open_days(due_date + timedelta(days=1), check_in_date)
        else:
            overdue_days = 0
        
        # Apply grace period
        if overdue_days <= grace:
            overdue_days = 0
        
        loan_results.append({
            "due": due_date.isoformat(),
            "renewals": renewals_granted,
            "overdue": overdue_days
        })
        
        # Track check-ins for suspension calculation
        if returned and overdue_days > 0:
            check_in_date = next_open_day(returned)
            member_check_ins[member].append((check_in_date, overdue_days))
    
    # Calculate suspensions
    member_suspensions = {}  # member -> last_suspension_end_date
    
    for member in member_check_ins:
        check_ins = member_check_ins[member]
        check_ins.sort()  # Sort by check-in date
        
        suspension_start = None
        
        for check_in_date, overdue_days in check_ins:
            # First day of suspension is day after check-in
            if suspension_start is None:
                suspension_start = check_in_date + timedelta(days=1)
            else:
                # If earlier suspension still running, start after it ends
                if suspension_start <= member_suspensions[member]:
                    suspension_start = member_suspensions[member] + timedelta(days=1)
                else:
                    suspension_start = check_in_date + timedelta(days=1)
            
            # Suspension lasts overdue_days calendar days
            suspension_end = suspension_start + timedelta(days=overdue_days - 1)
            member_suspensions[member] = suspension_end
    
    # Format suspensions output
    suspended = [
        {"member": member, "until": suspension_end.isoformat()}
        for member, suspension_end in member_suspensions.items()
    ]
    
    # Sort by until date descending, then by member name ascending
    suspended.sort(key=lambda x: (-date.fromisoformat(x["until"]).toordinal(), x["member"]))
    
    return {
        "loans": loan_results,
        "suspended": suspended
    }
