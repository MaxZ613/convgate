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
        """Check if library is open on given date"""
        if date in open_dates:
            return True
        if date in closed_dates:
            return False
        if date.isoweekday() in closed_weekdays:
            return False
        return True
    
    def next_open_day(date):
        """Get the next open day from date (inclusive)"""
        while not is_open(date):
            date += timedelta(days=1)
        return date
    
    def add_days(start_date, num_days):
        """Add calendar days and return the last day, adjusted to next open day if needed"""
        end_date = start_date + timedelta(days=num_days - 1)
        return next_open_day(end_date)
    
    def count_open_days(start_date, end_date):
        """Count open days from start_date to end_date inclusive"""
        count = 0
        current = start_date
        while current <= end_date:
            if is_open(current):
                count += 1
            current += timedelta(days=1)
        return count
    
    # Process each loan
    loan_results = []
    member_checkouts = defaultdict(list)  # member -> [(checkin_date, overdue_days), ...]
    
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
            new_due = add_days(request_date, kinds[kind]["renewal_days"])
            due_date = max(due_date, new_due)
            renewals_granted += 1
        
        # Calculate overdue days
        checkin_date = returned
        if returned:
            # Find the next open day on or after returned date
            checkin_date = next_open_day(returned)
        else:
            checkin_date = today
        
        overdue_days = 0
        if checkin_date > due_date:
            overdue_days = count_open_days(due_date + timedelta(days=1), checkin_date)
        
        # Apply grace period
        if overdue_days <= grace:
            overdue_days = 0
        
        loan_results.append({
            "due": due_date.strftime("%Y-%m-%d"),
            "renewals": renewals_granted,
            "overdue": overdue_days
        })
        
        # Track checkouts for suspension calculation
        if returned and overdue_days > 0:
            member_checkouts[member].append((checkin_date, overdue_days))
    
    # Calculate suspensions
    member_suspensions = {}
    for member in member_checkouts:
        # Sort checkouts by check-in date
        checkouts = sorted(member_checkouts[member], key=lambda x: x[0])
        
        suspension_end = None
        for checkin_date, overdue_days in checkouts:
            suspension_start = checkin_date + timedelta(days=1)
            if suspension_end and suspension_start <= suspension_end:
                suspension_start = suspension_end + timedelta(days=1)
            suspension_end = suspension_start + timedelta(days=overdue_days - 1)
            member_suspensions[member] = suspension_end
    
    # Format output
    suspended = []
    for member, until_date in sorted(member_suspensions.items(), 
                                     key=lambda x: (-x[1], x[0])):
        suspended.append({
            "member": member,
            "until": until_date.strftime("%Y-%m-%d")
        })
    
    return {
        "loans": loan_results,
        "suspended": suspended
    }
