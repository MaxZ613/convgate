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
        if date in open_dates:
            return True
        if date in closed_dates:
            return False
        return date.weekday() + 1 not in closed_weekdays
    
    def next_open_day(date):
        while not is_open(date):
            date += timedelta(days=1)
        return date
    
    def add_days(date, days):
        return date + timedelta(days=days - 1)
    
    def count_open_days_inclusive(start, end):
        count = 0
        current = start
        while current <= end:
            if is_open(current):
                count += 1
            current += timedelta(days=1)
        return count
    
    result_loans = []
    late = []
    member_suspensions = defaultdict(lambda: None)
    
    # Process loans in order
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
        due_date = add_days(borrowed, loan_days)
        due_date = next_open_day(due_date)
        
        # Process renewal requests
        renewals = 0
        for request_date in requests:
            if request_date > due_date:
                continue
            if renewals >= max_renewals:
                continue
            if reserved and reserved < request_date:
                continue
            
            renewals += 1
            new_due = add_days(request_date, renewal_days)
            new_due = next_open_day(new_due)
            due_date = max(due_date, new_due)
        
        # Calculate overdue days
        if returned:
            check_in_date = next_open_day(returned)
        else:
            check_in_date = today
        
        overdue_days = 0
        if check_in_date > due_date:
            overdue_days = count_open_days_inclusive(due_date + timedelta(days=1), check_in_date)
        
        if overdue_days <= grace:
            overdue_days = 0
        
        result_loans.append({
            "due": due_date.strftime("%Y-%m-%d"),
            "renewals": renewals,
            "overdue": overdue_days
        })
        
        # Handle suspensions
        if returned and overdue_days > 0:
            late.append((check_in_date, returned, member, overdue_days))
    
    for check_in_date, returned, member, overdue_days in sorted(late):
        if True:
            suspension_start = returned + timedelta(days=1)
            suspension_start = next_open_day(suspension_start)
            
            if member_suspensions[member]:
                current_suspension_end = member_suspensions[member]
                if suspension_start <= current_suspension_end:
                    suspension_start = current_suspension_end + timedelta(days=1)
            
            suspension_end = suspension_start + timedelta(days=overdue_days - 1)
            member_suspensions[member] = suspension_end
    
    # Format suspensions output
    suspended = []
    for member in sorted(member_suspensions.keys()):
        until = member_suspensions[member]
        suspended.append({
            "member": member,
            "until": until.strftime("%Y-%m-%d")
        })
    
    # Sort suspended by until date (descending) then by member name
    suspended.sort(key=lambda x: (-datetime.strptime(x["until"], "%Y-%m-%d").toordinal(), x["member"]))
    
    return {
        "loans": result_loans,
        "suspended": suspended
    }
