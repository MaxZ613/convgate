from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_EVEN

def add_months(d, months):
    y = d.year + (d.month - 1 + months) // 12
    m = (d.month - 1 + months) % 12 + 1
    # last day of month y,m
    if m == 12:
        next_month = date(y+1, 1, 1)
    else:
        next_month = date(y, m+1, 1)
    last_day = (next_month - timedelta(days=1)).day
    day = min(d.day, last_day)
    return date(y, m, day)

def is_working_day(d, holidays_set):
    if d.weekday() >= 5:
        return False
    if d in holidays_set:
        return False
    return True

def payment_date_from_due(due, holidays_set):
    if is_working_day(due, holidays_set):
        return due
    # find next working day
    d = due
    while True:
        d = d + timedelta(days=1)
        if is_working_day(d, holidays_set):
            next_wd = d
            break
    if next_wd.month != due.month or next_wd.year != due.year:
        # go backward from due to find last working day before due
        d = due
        while True:
            d = d - timedelta(days=1)
            if is_working_day(d, holidays_set):
                return d
    else:
        return next_wd

def interest_days(d1, d2):
    y1, m1, day1 = d1.year, d1.month, d1.day
    y2, m2, day2 = d2.year, d2.month, d2.day
    
    # check if d1 is last day of its month
    if m1 == 12:
        next_month = date(y1+1, 1, 1)
    else:
        next_month = date(y1, m1+1, 1)
    last_day_of_d1_month = (next_month - timedelta(days=1)).day
    
    if day1 == last_day_of_d1_month:
        day1 = 30
    
    if day2 == 31 and day1 == 30:
        day2 = 30
    
    return 360 * (y2 - y1) + 30 * (m2 - m1) + (day2 - day1)

def round_half_even_cents(x):
    # x is Decimal
    return int(x.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))

def solve(data):
    principal = data["principal"]
    rate = data["rate"]
    start = date.fromisoformat(data["start"])
    first_due = date.fromisoformat(data["first_due"])
    every = data["every"]
    count = data["count"]
    holidays = set(date.fromisoformat(h) for h in data.get("holidays", []))
    extras_raw = data.get("extras", [])
    
    extras = []
    for e in extras_raw:
        extras.append((date.fromisoformat(e["date"]), e["amount"]))
    
    # compute due dates
    due_dates = []
    for n in range(1, count+1):
        dd = add_months(first_due, (n-1)*every)
        due_dates.append(dd)
    
    # compute payment dates
    payment_dates = []
    for dd in due_dates:
        pd = payment_date_from_due(dd, holidays)
        payment_dates.append(pd)
    
    # regular principal part
    regular_principal = (principal * 100 // count) if False else None
    # principal / count rounded down to whole cent (amounts are in whole cents, integers)
    regular_principal = principal // count
    
    balance = principal
    rate_dec = Decimal(rate)
    
    results = []
    
    prev_due = start
    prev_payment_date = None  # for extras windowing; first payment uses "before its payment date"
    
    extras_sorted = sorted(extras, key=lambda x: x[0])
    
    used_extra_idx = [False] * len(extras_sorted)
    
    for n in range(1, count+1):
        due = due_dates[n-1]
        pdate = payment_dates[n-1]
        
        # Step 1: extras dated after previous payment date and before this payment date
        # for first payment: extras dated before its payment date
        extra_sum_step1 = 0
        for i, (edate, eamount) in enumerate(extras_sorted):
            if used_extra_idx[i]:
                continue
            if n == 1:
                cond = edate < pdate
            else:
                cond = (edate > prev_payment_date) and (edate < pdate)
            if cond:
                used_extra_idx[i] = True
                apply_amt = min(eamount, balance)
                balance -= apply_amt
                extra_sum_step1 += apply_amt
        
        # Step 2: interest on remaining balance for period prev_due -> due
        period_start = prev_due if n > 1 else start
        days = interest_days(period_start, due)
        interest_amt_exact = Decimal(balance) * rate_dec / Decimal(10000) * Decimal(days) / Decimal(360)
        interest_amt = round_half_even_cents(interest_amt_exact)
        
        # Step 3: extras dated on this payment date
        extra_sum_step3 = 0
        for i, (edate, eamount) in enumerate(extras_sorted):
            if used_extra_idx[i]:
                continue
            if edate == pdate:
                used_extra_idx[i] = True
                apply_amt = min(eamount, balance)
                balance -= apply_amt
                extra_sum_step3 += apply_amt
        
        extra_total = extra_sum_step1 + extra_sum_step3
        
        # Step 4: principal part
        if n == count:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        
        balance -= principal_part
        
        results.append({
            "date": pdate.isoformat(),
            "extra": extra_total,
            "interest": interest_amt,
            "principal": principal_part,
            "balance": balance
        })
        
        prev_due = due
        prev_payment_date = pdate
        
        if balance == 0:
            break
    
    return results
