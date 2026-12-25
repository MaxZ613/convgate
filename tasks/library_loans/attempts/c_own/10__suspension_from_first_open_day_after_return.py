import json
from datetime import datetime, timedelta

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
        """Add calendar days"""
        return date + timedelta(days=days)
    
    def get_due_date(start_date, period_days):
        """Get due date after period_days calendar days from start_date"""
        due = add_days(start_date, period_days - 1)
        return next_open_day(due)
    
    result_loans = []
    check_ins = []
    
    for loan in loans:
        member = loan["member"]
        kind = loan["kind"]
        borrowed = datetime.strptime(loan["borrowed"], "%Y-%m-%d").date()
        requests = [datetime.strptime(r, "%Y-%m-%d").date() for r in loan["requests"]]
        reserved = datetime.strptime(loan["reserved"], "%Y-%m-%d").date() if loan["reserved"] else None
        returned = datetime.strptime(loan["returned"], "%Y-%m-%d").date() if loan["returned"] else None
        
        requests.sort()
        
        due = get_due_date(borrowed, kinds[kind]["days"])
        renewals_granted = 0
        
        for request_date in requests:
            if request_date > due:
                continue
            
            if renewals_granted >= kinds[kind]["max_renewals"]:
                continue
            
            if reserved is not None and reserved < request_date:
                continue
            
            new_due = get_due_date(request_date, kinds[kind]["renewal_days"])
            due = max(due, new_due)
            renewals_granted += 1
        
        overdue = 0
        check_in_date = returned
        
        if returned is not None:
            check_in_date = next_open_day(returned)
        else:
            check_in_date = today
        
        if check_in_date > due:
            open_days_after_due = 0
            current = add_days(due, 1)
            while current <= check_in_date:
                if is_open(current):
                    open_days_after_due += 1
                current += timedelta(days=1)
            
            if open_days_after_due > grace:
                overdue = open_days_after_due
        
        result_loans.append({
            "due": due.strftime("%Y-%m-%d"),
            "renewals": renewals_granted,
            "overdue": overdue
        })
        
        if overdue > 0 and returned is not None:
            check_ins.append((returned, member, overdue))
    
    check_ins.sort()
    
    suspensions_map = {}
    
    for check_in_date, member, overdue_days in check_ins:
        suspension_start = next_open_day(add_days(check_in_date, 1))
        suspension_end = add_days(suspension_start, overdue_days - 1)
        
        if member in suspensions_map:
            prev_end = suspensions_map[member]
            if suspension_start <= add_days(prev_end, 1):
                suspension_start = add_days(prev_end, 1)
                suspension_end = add_days(suspension_start, overdue_days - 1)
        
        suspensions_map[member] = suspension_end
    
    suspended = []
    for member in sorted(suspensions_map.keys()):
        suspended.append({
            "member": member,
            "until": suspensions_map[member].strftime("%Y-%m-%d")
        })
    
    suspended.sort(key=lambda x: (-datetime.strptime(x["until"], "%Y-%m-%d").toordinal(), x["member"]))
    
    return {
        "loans": result_loans,
        "suspended": suspended
    }
