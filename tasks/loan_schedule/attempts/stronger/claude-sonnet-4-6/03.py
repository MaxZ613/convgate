def solve(data):
    from datetime import date, timedelta
    from decimal import Decimal, ROUND_HALF_EVEN
    import calendar
    
    principal = data['principal']
    rate = data['rate']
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
    
    extras = [(parse_date(e['date']), e['amount']) for e in extras_raw]
    
    def is_working_day(d):
        return d.weekday() < 5 and d not in holiday_dates
    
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
        if nwd.month == due.month and nwd.year == due.year:
            return nwd
        return prev_working_day(due)
    
    def add_months(d, months):
        m = d.month - 1 + months
        y = d.year + m // 12
        m = m % 12 + 1
        last_day = calendar.monthrange(y, m)[1]
        day = min(d.day, last_day)
        return date(y, m, day)
    
    def due_date(n):
        # payment n (1-indexed), due (n-1)*every months after first_due
        return add_months(first_due, (n-1)*every)
    
    def interest_days(d1, d2):
        y1, m1, day1 = d1.year, d1.month, d1.day
        y2, m2, day2 = d2.year, d2.month, d2.day
        # Step 1: if d1 is last day of its month, set day1=30
        last1 = calendar.monthrange(y1, m1)[1]
        if day1 == last1:
            day1 = 30
        # Step 2: if day2 is 31 and day1 is now 30, set day2=30
        if day2 == 31 and day1 == 30:
            day2 = 30
        return 360*(y2-y1) + 30*(m2-m1) + (day2-day1)
    
    def calc_interest(balance, days):
        # balance * rate / 10000 * days / 360, round half to even
        result = Decimal(balance) * Decimal(rate) / Decimal(10000) * Decimal(days) / Decimal(360)
        return int(result.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))
    
    regular_principal = principal // count
    
    balance = principal
    schedule = []
    prev_payment_date = start
    
    for n in range(1, count+1):
        due = due_date(n)
        pdate = payment_date(due)
        prev_due = start if n == 1 else due_date(n-1)
        
        days = interest_days(prev_due, due)
        
        # Step 1: extras after prev_payment_date and before pdate
        step1_extras = sorted([e for e in extras if prev_payment_date < e[0] < pdate], key=lambda x: x[0])
        extra_sum = 0
        for edate, eamt in step1_extras:
            used = min(eamt, balance)
            balance -= used
            extra_sum += used
        
        # Step 2: interest on current balance
        interest = calc_interest(balance, days)
        
        # Step 3: extras on pdate
        step3_extras = sorted([e for e in extras if e[0] == pdate], key=lambda x: x[0])
        for edate, eamt in step3_extras:
            used = min(eamt, balance)
            balance -= used
            extra_sum += used
        
        # Step 4: principal
        if n == count:
            princ = balance
        else:
            princ = min(regular_principal, balance)
        balance -= princ
        
        schedule.append({
            'date': fmt_date(pdate),
            'extra': extra_sum,
            'interest': interest,
            'principal': princ,
            'balance': balance
        })
        
        prev_payment_date = pdate
        
        if balance == 0:
            break
    
    return schedule
