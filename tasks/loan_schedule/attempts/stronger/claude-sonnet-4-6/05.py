def solve(data):
    from datetime import date, timedelta
    from decimal import Decimal, ROUND_HALF_EVEN
    import calendar
    
    principal = data['principal']
    rate = Decimal(data['rate'])
    start_str = data['start']
    first_due_str = data['first_due']
    every = data['every']
    count = data['count']
    holidays = set(data['holidays'])
    extras_raw = data['extras']
    
    def parse_date(s):
        y, m, d = s.split('-')
        return date(int(y), int(m), int(d))
    
    def fmt_date(d):
        return d.strftime('%Y-%m-%d')
    
    start = parse_date(start_str)
    first_due = parse_date(first_due_str)
    holiday_dates = set(parse_date(h) for h in holidays)
    
    extras = []
    for e in extras_raw:
        extras.append((parse_date(e['date']), e['amount']))
    
    def is_working_day(d):
        return d.weekday() < 5 and d not in holiday_dates
    
    def next_working_day(d):
        d = d + timedelta(days=1)
        while not is_working_day(d):
            d = d + timedelta(days=1)
        return d
    
    def prev_working_day(d):
        d = d - timedelta(days=1)
        while not is_working_day(d):
            d = d - timedelta(days=1)
        return d
    
    def payment_date(due):
        if is_working_day(due):
            return due
        nwd = next_working_day(due)
        if nwd.month == due.month:
            return nwd
        return prev_working_day(due)
    
    def add_months(d, months):
        m = d.month - 1 + months
        y = d.year + m // 12
        m = m % 12 + 1
        last_day = calendar.monthrange(y, m)[1]
        day = min(d.day, last_day)
        return date(y, m, day)
    
    def interest_days(d1, d2):
        y1, m1, day1 = d1.year, d1.month, d1.day
        y2, m2, day2 = d2.year, d2.month, d2.day
        last1 = calendar.monthrange(y1, m1)[1]
        if day1 == last1:
            day1 = 30
        if day2 == 31 and day1 == 30:
            day2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (day2 - day1)
    
    def calc_interest(balance, days):
        result = Decimal(balance) * rate / Decimal(10000) * Decimal(days) / Decimal(360)
        return int(result.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))
    
    regular_principal = principal // count
    
    due_dates = []
    for n in range(count):
        due = add_months(first_due, n * every)
        due_dates.append(due)
    
    payment_dates = [payment_date(d) for d in due_dates]
    
    balance = principal
    result = []
    prev_due = start
    prev_pay_date = start  # for extra payment filtering
    
    for i in range(count):
        due = due_dates[i]
        pay_date = payment_dates[i]
        
        # Step 1: extras after prev_pay_date and before this pay_date
        extra_total = 0
        for (ed, ea) in extras:
            if (i == 0 and ed < pay_date) or (i > 0 and prev_pay_date < ed < pay_date):
                used = min(ea, balance)
                balance -= used
                extra_total += used
        
        # Step 2: interest on current balance for period prev_due to due
        days = interest_days(prev_due, due)
        interest = calc_interest(balance, days)
        
        # Step 3: extras on this pay_date
        for (ed, ea) in extras:
            if ed == pay_date:
                used = min(ea, balance)
                balance -= used
                extra_total += used
        
        # Step 4: principal
        if i == count - 1:
            princ = balance
        else:
            princ = min(regular_principal, balance)
        balance -= princ
        
        result.append({
            'date': fmt_date(pay_date),
            'extra': extra_total,
            'interest': interest,
            'principal': princ,
            'balance': balance
        })
        
        prev_due = due
        prev_pay_date = pay_date
        
        if balance == 0:
            break
    
    return result
