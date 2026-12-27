import datetime
from decimal import Decimal, ROUND_HALF_EVEN

def add_months(y, m, d, months):
    total = (y * 12 + (m - 1)) + months
    ny = total // 12
    nm = total % 12 + 1
    # last day of ny, nm
    if nm == 12:
        last_day = 31
    else:
        next_month_first = datetime.date(ny + (1 if nm == 12 else 0), (nm % 12) + 1, 1)
        last_day = (next_month_first - datetime.timedelta(days=1)).day
    nd = min(d, last_day)
    return datetime.date(ny, nm, nd)

def is_working_day(d, holiday_set):
    if d.weekday() >= 5:
        return False
    if d in holiday_set:
        return False
    return True

def next_working_day(d, holiday_set):
    nd = d
    while not is_working_day(nd, holiday_set):
        nd += datetime.timedelta(days=1)
    return nd

def prev_working_day(d, holiday_set):
    nd = d
    while not is_working_day(nd, holiday_set):
        nd -= datetime.timedelta(days=1)
    return nd

def payment_date(due, holiday_set):
    if is_working_day(due, holiday_set):
        return due
    nxt = next_working_day(due, holiday_set)
    if nxt.month != due.month or nxt.year != due.year:
        return prev_working_day(due, holiday_set)
    return nxt

def interest_days(d1, d2):
    y1, m1, day1 = d1.year, d1.month, d1.day
    y2, m2, day2 = d2.year, d2.month, d2.day
    
    # check if d1 is last day of its month
    if m1 == 12:
        last_day1 = 31
    else:
        next_month_first = datetime.date(y1, m1, 1)
        # compute last day of month m1, y1
        if m1 == 12:
            nm, ny = 1, y1 + 1
        else:
            nm, ny = m1 + 1, y1
        last_day1 = (datetime.date(ny, nm, 1) - datetime.timedelta(days=1)).day
    
    if day1 == last_day1:
        day1 = 30
    
    if day2 == 31 and day1 == 30:
        day2 = 30
    
    days = 360 * (y2 - y1) + 30 * (m2 - m1) + (day2 - day1)
    return days

def round_cents(x: Decimal) -> int:
    return int(x.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))

def solve(data):
    principal = data["principal"]
    rate = data["rate"]
    start = datetime.date.fromisoformat(data["start"])
    first_due = datetime.date.fromisoformat(data["first_due"])
    every = data["every"]
    count = data["count"]
    holidays = set(datetime.date.fromisoformat(h) for h in data.get("holidays", []))
    extras_in = data.get("extras", [])
    
    # parse extras
    extras = []
    for e in extras_in:
        extras.append((datetime.date.fromisoformat(e["date"]), e["amount"]))
    
    # compute due dates
    fy, fm, fd = first_due.year, first_due.month, first_due.day
    due_dates = []
    for n in range(1, count + 1):
        months_offset = (n - 1) * every
        dd = add_months(fy, fm, fd, months_offset)
        due_dates.append(dd)
    
    # compute payment dates
    pay_dates = [payment_date(dd, holidays) for dd in due_dates]
    
    regular_principal = (principal * 100 // count) if False else None
    # regular principal part = principal / count rounded down to whole cent
    # principal and count are integers (cents), so regular part in cents:
    regular_principal = principal // count
    
    rate_dec = Decimal(rate) / Decimal(10000)
    
    balance = Decimal(principal)
    results = []
    
    prev_payment_date = start  # for first payment, "before its payment date" counts dates before pay_dates[0]
    prev_due_date = start
    
    extras_sorted = extras  # we'll filter by date ranges
    
    used_extra_indices = set()
    
    for n in range(1, count + 1):
        due = due_dates[n - 1]
        pdate = pay_dates[n - 1]
        
        if balance <= 0:
            break
        
        # Step 1: extras dated after previous payment date and before this payment date
        # for first payment: extras dated before pdate (i.e. < pdate)
        extra_step1 = Decimal(0)
        for idx, (edate, eamount) in enumerate(extras):
            if idx in used_extra_indices:
                continue
            if n == 1:
                cond = edate < pdate
            else:
                cond = (edate > prev_payment_date) and (edate < pdate)
            if cond:
                use_amt = min(Decimal(eamount), balance)
                balance -= use_amt
                extra_step1 += use_amt
                used_extra_indices.add(idx)
        
        # Step 2: interest on balance left, for period from prev_due_date to due
        if n == 1:
            period_start = start
        else:
            period_start = due_dates[n - 2]
        period_end = due
        
        days = interest_days(period_start, period_end)
        interest_amt = balance * rate_dec * Decimal(days) / Decimal(360)
        interest_rounded = round_cents(interest_amt)
        
        # Step 3: extras dated on this payment date
        extra_step3 = Decimal(0)
        for idx, (edate, eamount) in enumerate(extras):
            if idx in used_extra_indices:
                continue
            if edate == pdate:
                use_amt = min(Decimal(eamount), balance)
                balance -= use_amt
                extra_step3 += use_amt
                used_extra_indices.add(idx)
        
        # Step 4: principal part
        if n == count:
            principal_part = balance
        else:
            principal_part = min(Decimal(regular_principal), balance)
        
        balance -= principal_part
        
        total_extra = extra_step1 + extra_step3
        
        results.append({
            "date": pdate.isoformat(),
            "extra": int(total_extra),
            "interest": int(interest_rounded),
            "principal": int(principal_part),
            "balance": int(balance)
        })
        
        prev_payment_date = pdate
        prev_due_date = due
        
        if balance <= 0:
            break
    
    return results
