from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_EVEN

def add_months(d, months):
    y = d.year + (d.month - 1 + months) // 12
    m = (d.month - 1 + months) % 12 + 1
    return y, m

def last_day_of_month(y, m):
    if m == 12:
        nd = date(y + 1, 1, 1)
    else:
        nd = date(y, m + 1, 1)
    return (nd - timedelta(days=1)).day

def due_date(first_due, n, every):
    months = (n - 1) * every
    y, m = add_months(first_due, months)
    day = first_due.day
    ld = last_day_of_month(y, m)
    if day > ld:
        day = ld
    return date(y, m, day)

def is_working_day(d, holiday_set):
    if d.weekday() >= 5:
        return False
    if d in holiday_set:
        return False
    return True

def payment_date(due, holiday_set):
    if is_working_day(due, holiday_set):
        return due
    # next working day after due
    d = due + timedelta(days=1)
    while not is_working_day(d, holiday_set):
        d += timedelta(days=1)
    if d.month != due.month or d.year != due.year:
        # go back to last working day before due
        d2 = due - timedelta(days=1)
        while not is_working_day(d2, holiday_set):
            d2 -= timedelta(days=1)
        return d2
    return d

def interest_days(d1, d2):
    y1, m1, day1 = d1.year, d1.month, d1.day
    y2, m2, day2 = d2.year, d2.month, d2.day
    
    # check if d1 is last day of its month
    ld1 = last_day_of_month(y1, m1)
    if day1 == ld1:
        day1 = 30
    
    if day2 == 31 and day1 == 30:
        day2 = 30
    
    return 360 * (y2 - y1) + 30 * (m2 - m1) + (day2 - day1)

def round_half_even_cents(value):
    # value is a Decimal
    return int(value.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))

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
    
    # Compute due dates and payment dates for all payments
    due_dates = []
    pay_dates = []
    for n in range(1, count + 1):
        dd = due_date(first_due, n, every)
        due_dates.append(dd)
        pd = payment_date(dd, holidays)
        pay_dates.append(pd)
    
    regular_principal = (principal * 100 // count) // 100  # floor division in cents, principal already in cents (int)
    # Actually principal is in whole cents (int), divide by count, floor
    regular_principal = principal // count
    
    balance = principal
    result = []
    
    rate_dec = Decimal(rate)
    
    prev_payment_date = None  # for extras range in step 1
    prev_due_date = start  # period start for first payment
    
    extras_used = [False] * len(extras)  # not needed, we consume by date ranges
    
    for n in range(count):
        dd = due_dates[n]
        pd = pay_dates[n]
        
        if balance <= 0:
            break
        
        # Step 1: extra payments dated after previous payment date and before this payment date
        # For first payment: extras dated before this payment date
        extra_used_total = 0
        
        if n == 0:
            lower_bound = None  # no lower bound, meaning "before pd" only
        else:
            lower_bound = prev_payment_date
        
        for i, (edate, eamount) in enumerate(extras):
            if eamount <= 0:
                continue
            if edate >= pd:
                continue
            if lower_bound is not None and edate <= lower_bound:
                continue
            # apply this extra payment (step 1)
            use = min(eamount, balance)
            balance -= use
            extra_used_total += use
            extras[i] = (edate, eamount - use)
        
        # Step 2: interest on remaining balance
        if n == 0:
            period_start = start
        else:
            period_start = due_dates[n - 1]
        period_end = dd
        
        days = interest_days(period_start, period_end)
        
        interest_exact = Decimal(balance) * rate_dec / Decimal(10000) * Decimal(days) / Decimal(360)
        interest_amount = round_half_even_cents(interest_exact)
        
        # Step 3: extra payments dated on this payment date
        for i, (edate, eamount) in enumerate(extras):
            if eamount <= 0:
                continue
            if edate == pd:
                use = min(eamount, balance)
                balance -= use
                extra_used_total += use
                extras[i] = (edate, eamount - use)
        
        # Step 4: principal part
        if n == count - 1:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        
        balance -= principal_part
        
        result.append({
            "date": pd.isoformat(),
            "extra": extra_used_total,
            "interest": interest_amount,
            "principal": principal_part,
            "balance": balance
        })
        
        prev_payment_date = pd
        
        if balance == 0:
            break
    
    return result
