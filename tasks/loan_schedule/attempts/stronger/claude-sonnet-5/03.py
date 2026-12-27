from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_EVEN

def add_months(d, months):
    y = d.year + (d.month - 1 + months) // 12
    m = (d.month - 1 + months) % 12 + 1
    return y, m

def last_day_of_month(y, m):
    if m == 12:
        ny, nm = y + 1, 1
    else:
        ny, nm = y, m + 1
    return (date(ny, nm, 1) - timedelta(days=1)).day

def due_date(first_due, n, every):
    # payment n: (n-1)*every months after first_due
    months = (n - 1) * every
    y, m = add_months(first_due, months)
    day = first_due.day
    ld = last_day_of_month(y, m)
    if day > ld:
        day = ld
    return date(y, m, day)

def is_working_day(d, holidays_set):
    if d.weekday() >= 5:
        return False
    if d in holidays_set:
        return False
    return True

def payment_date(due, holidays_set):
    if is_working_day(due, holidays_set):
        return due
    # next working day after due
    d = due
    while True:
        d = d + timedelta(days=1)
        if is_working_day(d, holidays_set):
            break
    if d.month != due.month or d.year != due.year:
        # go back to last working day before due
        d = due
        while True:
            d = d - timedelta(days=1)
            if is_working_day(d, holidays_set):
                break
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

def round_cents(x):
    # x is a Decimal, round half to even to integer
    return int(x.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))

def parse_date(s):
    y, m, d = s.split('-')
    return date(int(y), int(m), int(d))

def fmt_date(d):
    return d.strftime('%Y-%m-%d')

def solve(data):
    principal = data['principal']
    rate = data['rate']
    start = parse_date(data['start'])
    first_due = parse_date(data['first_due'])
    every = data['every']
    count = data['count']
    holidays_set = set(parse_date(h) for h in data['holidays'])
    extras_raw = data['extras']
    
    extras = []
    for e in extras_raw:
        extras.append((parse_date(e['date']), e['amount']))
    
    # regular principal part
    regular_principal = principal // count  # rounded down to whole cent (already integer cents)
    
    balance = principal
    
    results = []
    
    prev_payment_date = None
    prev_due_date = start
    
    extras_sorted = sorted(extras, key=lambda x: x[0])
    extra_idx = 0
    n_extras = len(extras_sorted)
    
    for n in range(1, count + 1):
        due = due_date(first_due, n, every)
        pdate = payment_date(due, holidays_set)
        
        # Step 1: extras dated after previous payment date and before this payment date
        # for first payment, these are extras dated before its payment date
        extra_used_step1 = 0
        if n == 1:
            # all extras strictly before pdate
            lower_bound = None  # no lower bound
        else:
            lower_bound = prev_payment_date
        
        # collect extras to apply in step1: date < pdate, and date > lower_bound (if exists)
        # we need to process in date order, and only those not yet used
        # iterate through sorted extras
        i = 0
        new_extras_sorted = []
        for (edate, eamt) in extras_sorted:
            if lower_bound is not None:
                cond1 = edate > lower_bound
            else:
                cond1 = True
            if cond1 and edate < pdate:
                # apply this extra now (step 1)
                amt_to_use = min(eamt, balance)
                balance -= amt_to_use
                extra_used_step1 += amt_to_use
                # fully consumed the extra payment (per spec, extra payment itself is just amount dated, 
                # not reduced partially in records - but we need to not double count)
                # we remove it entirely since it's applied once
                continue
            else:
                new_extras_sorted.append((edate, eamt))
        extras_sorted = new_extras_sorted
        
        # Step 2: interest on balance left, for period prev_due_date -> due
        days = interest_days(prev_due_date, due)
        if balance > 0 and days != 0:
            bal_dec = Decimal(balance)
            rate_dec = Decimal(rate)
            days_dec = Decimal(days)
            interest_exact = bal_dec * rate_dec / Decimal(10000) * days_dec / Decimal(360)
            interest = round_cents(interest_exact)
        else:
            interest = 0
        
        # Step 3: extras dated on this payment date (pdate)
        extra_used_step3 = 0
        new_extras_sorted2 = []
        for (edate, eamt) in extras_sorted:
            if edate == pdate:
                amt_to_use = min(eamt, balance)
                balance -= amt_to_use
                extra_used_step3 += amt_to_use
                continue
            else:
                new_extras_sorted2.append((edate, eamt))
        extras_sorted = new_extras_sorted2
        
        total_extra = extra_used_step1 + extra_used_step3
        
        # Step 4: principal part
        if n == count:
            princ = balance
        else:
            princ = min(regular_principal, balance)
        
        balance -= princ
        
        results.append({
            "date": fmt_date(pdate),
            "extra": total_extra,
            "interest": interest,
            "principal": princ,
            "balance": balance
        })
        
        prev_due_date = due
        prev_payment_date = pdate
        
        if balance == 0:
            break
    
    return results
