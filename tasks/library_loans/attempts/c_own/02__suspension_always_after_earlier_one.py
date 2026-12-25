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
    
    def add_days(d, days):
        result = d + timedelta(days=days - 1)
        return next_open_day(result)
    
    def count_open_days(start, end):
        count = 0
        d = start
        while d <= end:
            if is_open(d):
                count += 1
            d += timedelta(days=1)
        return count
    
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
        
        due = add_days(borrowed, kinds[kind]["days"])
        renewals = 0
        
        for request_date in requests:
            if request_date > due:
                continue
            
            if renewals >= kinds[kind]["max_renewals"]:
                continue
            
            if reserved and reserved < request_date:
                continue
            
            renewals += 1
            new_due = add_days(request_date, kinds[kind]["renewal_days"])
            due = max(due, new_due)
        
        result_loans.append({"due": due.isoformat(), "renewals": renewals, "overdue": 0})
        
        if returned:
            check_in_date = next_open_day(returned)
            check_ins.append((check_in_date, member, len(result_loans) - 1, due))
        else:
            open_days = count_open_days(due + timedelta(days=1), today)
            if open_days > grace:
                result_loans[-1]["overdue"] = open_days
    
    check_ins.sort(key=lambda x: x[0])
    
    member_suspensions = {}
    
    for check_in_date, member, loan_idx, due in check_ins:
        overdue_count = count_open_days(due + timedelta(days=1), check_in_date)
        
        if overdue_count <= grace:
            overdue_count = 0
        
        result_loans[loan_idx]["overdue"] = overdue_count
        
        if overdue_count > 0:
            if member not in member_suspensions:
                suspension_start = check_in_date + timedelta(days=1)
            else:
                suspension_start = member_suspensions[member] + timedelta(days=1)
            
            suspension_end = suspension_start + timedelta(days=overdue_count - 1)
            member_suspensions[member] = suspension_end
    
    suspended_list = []
    for member, until in member_suspensions.items():
        suspended_list.append({"member": member, "until": until})
    
    suspended_list.sort(key=lambda x: (-x["until"].toordinal(), x["member"]))
    
    return {
        "loans": result_loans,
        "suspended": [{"member": s["member"], "until": s["until"].strftime("%Y-%m-%d")} for s in suspended_list]
    }
