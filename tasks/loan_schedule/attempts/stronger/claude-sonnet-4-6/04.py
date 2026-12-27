def solve(data):
    from datetime import date, timedelta
    import calendar
    from decimal import Decimal, ROUND_HALF_EVEN
    
    principal = data['principal']
    rate = data['rate']
    start = date.fromisoformat(data['start'])
    first_due = date.fromisoformat(data['first_due'])
    every = data['every']
    count = data['count']
    holidays = set(date.fromisoformat(d) for d in data['holidays'])
    extras = [(date.fromisoformat(e['date']), e['amount']) for e in data['extras']]
    
    def add_months(d, months):
        m = d.month - 1 + months
        year = d.year + m // 12
        month = m % 12 + 1
        day = min(d.day, calendar.monthrange(year, month)[1])
        return date(year, month, day)
    
    def is_working_day(d):
        return d.weekday() < 5 and d not in holidays
    
    def next_working_day(d):
        d2 = d + timedelta(days=1)
        while not is_working_day(d2):
            d2 += timedelta(days=1)
        return d2
    
    def prev_working_day(d):
        d2 = d - timedelta(days=1)
        while not is_working_day(d2):
            d2 -= timedelta(days=1)
        return d2
    
    def payment_date(due):
        if is_working_day(due):
            return due
        nwd = next_working_day(due)
        if nwd.month == due.month:
            return nwd
        return prev_working_day(due)
    
    def interest_days(d1, d2):
        y1, m1, day1 = d1.year, d1.month, d1.day
        y2, m2, day2 = d2.year, d2.month, d2.day
        # Step 1: if d1 is last day of its month, set d1 to 30
        last1 = calendar.monthrange(y1, m1)[1]
        if day1 == last1:
            day1 = 30
        # Step 2: if d2 is 31 and d1 is now 30, set d2 to 30
        if day2 == 31 and day1 == 30:
            day2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (day2 - day1)
    
    def calc_interest(balance, days):
        # interest = balance * rate / 10000 * days / 360, round half to even
        result = Decimal(balance) * Decimal(rate) / Decimal(10000) * Decimal(days) / Decimal(360)
        return int(result.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))
    
    regular_principal = principal // count
    balance = principal
    
    # Build due dates and payment dates
    due_dates = []
    pay_dates = []
    for n in range(1, count + 1):
        due = add_months(first_due, (n - 1) * every)
        due_dates.append(due)
        pay_dates.append(payment_date(due))
    
    # Sort extras
    extras_sorted = sorted(extras, key=lambda x: x[0])
    
    result = []
    prev_pay_date = start  # for extra payment filtering for first payment
    
    for i in range(count):
        due = due_dates[i]
        pay = pay_dates[i]
        is_last = (i == count - 1)
        
        # Step 1: extras after prev_pay_date and before this pay_date
        extra_used = 0
        for ed, ea in extras_sorted:
            if ed > prev_pay_date and ed < pay:
                use = min(ea, balance)
                balance -= use
                extra_used += use
        
        # Step 2: calc interest on remaining balance
        prev_due = start if i == 0 else due_dates[i - 1]
        days = interest_days(prev_due, due)
        interest = calc_interest(balance, days)
        
        # Step 3: extras on this pay_date
        for ed, ea in extras_sorted:
            if ed == pay:
                use = min(ea, balance)
                balance -= use
                extra_used += use
        
        # Step 4: principal
        if is_last:
            princ = balance
        else:
            princ = min(regular_principal, balance)
        balance -= princ
        
        result.append({
            'date': pay.isoformat(),
            'extra': extra_used,
            'interest': interest,
            'principal': princ,
            'balance': balance
        })
        
        prev_pay_date = pay
        
        if balance == 0:
            break
    
    return result
