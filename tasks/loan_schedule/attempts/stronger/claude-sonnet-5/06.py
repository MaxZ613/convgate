from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_EVEN

def parse_date(s):
    y, m, d = map(int, s.split('-'))
    return date(y, m, d)

def add_months(d, months):
    y = d.year
    m = d.month + months
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return y, m

def days_in_month(y, m):
    if m == 12:
        nxt = date(y + 1, 1, 1)
    else:
        nxt = date(y, m + 1, 1)
    return (nxt - date(y, m, 1)).days

def due_date(first_due, n, every):
    # payment n: (n-1)*every months after first_due
    y, m = add_months(first_due, (n - 1) * every)
    day = first_due.day
    dim = days_in_month(y, m)
    if day > dim:
        day = dim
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
    dim1 = days_in_month(y1, m1)
    if day1 == dim1:
        day1 = 30
    
    if day2 == 31 and day1 == 30:
        day2 = 30
    
    return 360 * (y2 - y1) + 30 * (m2 - m1) + (day2 - day1)

def round_cents(x: Decimal):
    return int(x.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))

def solve(data):
    principal = data["principal"]
    rate = data["rate"]
    start = parse_date(data["start"])
    first_due = parse_date(data["first_due"])
    every = data["every"]
    count = data["count"]
    holidays = set(parse_date(h) for h in data.get("holidays", []))
    extras_in = data.get("extras", [])
    
    extras = []
    for e in extras_in:
        extras.append((parse_date(e["date"]), e["amount"]))
    
    # compute due dates
    due_dates = [due_date(first_due, n, every) for n in range(1, count + 1)]
    
    # compute payment dates
    pay_dates = [payment_date(dd, holidays) for dd in due_dates]
    
    regular_principal = (principal * 1) // count  # floor division, in cents
    # principal / count rounded down to whole cent
    # principal is in cents already (int), so:
    regular_principal = principal // count
    
    balance = principal
    rate_dec = Decimal(rate) / Decimal(10000)
    
    results = []
    
    prev_pay_date = start  # for first payment, "before its payment date" counting from start conceptually
    # but per spec: "For the first payment, these are all extra payments dated before its payment date."
    # for subsequent payments: "dated after the previous payment date and before this payment date"
    
    prev_due_date = start  # due date before first payment is start, per interest period spec
    
    used_extra_idx = [False] * len(extras)
    
    for n in range(count):
        this_due = due_dates[n]
        this_pay = pay_dates[n]
        
        extra_sum = 0
        
        # Step 1: extras before this payment date (and after previous payment date, except first)
        if n == 0:
            # all extras dated before this payment date
            for i, (edate, eamt) in enumerate(extras):
                if not used_extra_idx[i] and edate < this_pay:
                    use = min(eamt, balance)
                    balance -= use
                    extra_sum += use
                    used_extra_idx[i] = True
        else:
            prev_pay = pay_dates[n - 1]
            for i, (edate, eamt) in enumerate(extras):
                if not used_extra_idx[i] and prev_pay < edate < this_pay:
                    use = min(eamt, balance)
                    balance -= use
                    extra_sum += use
                    used_extra_idx[i] = True
        
        # Step 2: interest on remaining balance, period from prev_due_date to this_due
        days = interest_days(prev_due_date, this_due)
        interest_exact = Decimal(balance) * rate_dec * Decimal(days) / Decimal(360)
        interest_amt = round_cents(interest_exact)
        
        # Step 3: extras dated on this payment date
        for i, (edate, eamt) in enumerate(extras):
            if not used_extra_idx[i] and edate == this_pay:
                use = min(eamt, balance)
                balance -= use
                extra_sum += use
                used_extra_idx[i] = True
        
        # Step 4: principal part
        if n == count - 1:
            # last payment: whole remaining balance
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        
        balance -= principal_part
        
        results.append({
            "date": this_pay.isoformat(),
            "extra": extra_sum,
            "interest": interest_amt,
            "principal": principal_part,
            "balance": balance
        })
        
        prev_due_date = this_due
        
        if balance == 0:
            break
    
    return results
