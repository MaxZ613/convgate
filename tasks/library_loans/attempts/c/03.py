from datetime import datetime, timedelta
from json import dumps

def solve(data):
    today = datetime.strptime(data["today"], "%Y-%m-%d").date()
    grace = data["grace"]
    closed_weekdays = set(data["closed_weekdays"])
    closed_dates = set(datetime.strptime(d, "%Y-%m-%d").date() for d in data["closed_dates"])
    open_dates = set(datetime.strptime(d, "%Y-%m-%d").date() for d in data["open_dates"])
    kinds = data["kinds"]
    loans = data["loans"]
    
    def is_open(d):
        if d in open_dates:
            return True
        if d in closed_dates:
            return False
        return d.weekday() + 1 not in closed_weekdays
    
    def next_open_day(d):
        while not is_open(d):
            d += timedelta(days=1)
        return d
    
    def add_days(d, num_days):
        return d + timedelta(days=num_days)
    
    def count_open_days_between(start, end):
        """Count open days from start (inclusive) to end (inclusive)"""
        count = 0
        current = start
        while current <= end:
            if is_open(current):
                count += 1
            current += timedelta(days=1)
        return count
    
    # Process each loan
    loan_results = []
    member_suspensions = {}  # member -> list of (check_in_date, overdue_days)
    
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
        due = add_days(borrowed, loan_days - 1)
        due = next_open_day(due)
        
        renewals_granted = 0
        
        # Process renewal requests
        for request_date in requests:
            if request_date > due:
                continue
            
            if renewals_granted >= max_renewals:
                continue
            
            if reserved is not None and reserved < request_date:
                continue
            
            renewals_granted += 1
            new_due = add_days(request_date, renewal_days - 1)
            new_due = next_open_day(new_due)
            due = max(due, new_due)
        
        # Calculate overdue days
        if returned is None:
            check_in_date = today
        else:
            check_in_date = next_open_day(returned)
        
        overdue_days = 0
        if check_in_date > due:
            overdue_days = count_open_days_between(add_days(due, 1), check_in_date)
        
        if overdue_days <= grace:
            overdue_days = 0
        
        loan_results.append({
            "due": due.strftime("%Y-%m-%d"),
            "renewals": renewals_granted,
            "overdue": overdue_days
        })
        
        # Track suspensions
        if overdue_days > 0 and returned is not None:
            if member not in member_suspensions:
                member_suspensions[member] = []
            member_suspensions[member].append((check_in_date, overdue_days))
    
    # Calculate suspension periods
    suspended_result = []
    for member in member_suspensions:
        checks = sorted(member_suspensions[member], key=lambda x: x[0])
        
        suspension_start = None
        suspension_end = None
        
        for check_in_date, overdue_days in checks:
            if suspension_start is None:
                suspension_start = add_days(check_in_date, 1)
                suspension_end = add_days(suspension_start, overdue_days - 1)
            else:
                new_start = add_days(check_in_date, 1)
                if new_start <= suspension_end:
                    suspension_end = add_days(suspension_end, overdue_days)
                else:
                    suspension_start = new_start
                    suspension_end = add_days(new_start, overdue_days - 1)
        
        suspended_result.append({
            "member": member,
            "until": suspension_end.strftime("%Y-%m-%d")
        })
    
    # Sort suspended: latest until first, then alphabetically by member
    suspended_result.sort(key=lambda x: (-datetime.strptime(x["until"], "%Y-%m-%d").toordinal(), x["member"]))
    
    return {
        "loans": loan_results,
        "suspended": suspended_result
    }
