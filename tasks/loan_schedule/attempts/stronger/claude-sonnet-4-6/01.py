def solve(data):
    from datetime import date, timedelta
    import calendar
    
    principal_total = data["principal"]
    rate = data["rate"]
    start_str = data["start"]
    first_due_str = data["first_due"]
    every = data["every"]
    count = data["count"]
    holidays = set(data["holidays"])
    extras_raw = data["extras"]
    
    def parse_date(s):
        y, m, d = s.split("-")
        return date(int(y), int(m), int(d))
    
    def date_str(d):
        return d.strftime("%Y-%m-%d")
    
    start = parse_date(start_str)
    first_due = parse_date(first_due_str)
    holiday_dates = set(parse_date(h) for h in holidays)
    extras = [(parse_date(e["date"]), e["amount"]) for e in extras_raw]
    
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
        y, m, day = d.year, d.month, d.day
        m += months
        y += (m - 1) // 12
        m = (m - 1) % 12 + 1
        last_day = calendar.monthrange(y, m)[1]
        day = min(day, last_day)
        return date(y, m, day)
    
    def days_30_360(d1, d2):
        y1, m1, day1 = d1.year, d1.month, d1.day
        y2, m2, day2 = d2.year, d2.month, d2.day
        last1 = calendar.monthrange(y1, m1)[1]
        if day1 == last1:
            day1 = 30
        if day2 == 31 and day1 == 30:
            day2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (day2 - day1)
    
    def round_half_even(x):
        import math
        floored = math.floor(x)
        frac = x - floored
        if abs(frac - 0.5) < 1e-9:
            if floored % 2 == 0:
                return floored
            else:
                return floored + 1
        elif frac > 0.5:
            return floored + 1
        else:
            return floored
    
    reg_principal = principal_total // count
    
    due_dates = []
    for n in range(1, count + 1):
        due = add_months(first_due, (n - 1) * every)
        due_dates.append(due)
    
    pay_dates = [payment_date(d) for d in due_dates]
    
    # Sort extras
    extras_sorted = sorted(extras, key=lambda x: x[0])
    
    balance = principal_total
    result = []
    prev_pay_date = start
    
    for i in range(count):
        due = due_dates[i]
        pdate = pay_dates[i]
        prev_due = start if i == 0 else due_dates[i - 1]
        
        # Step 1: extras after prev_pay_date and before pdate
        extra_used = 0
        for ed, ea in extras_sorted:
            if ed > prev_pay_date and ed < pdate:
                used = min(ea, balance)
                balance -= used
                extra_used += used
        
        # Step 2: interest on current balance for whole period
        days = days_30_360(prev_due, due)
        interest_exact = balance * rate / 10000 * days / 360
        interest = round_half_even(interest_exact)
        
        # Step 3: extras on pdate
        for ed, ea in extras_sorted:
            if ed == pdate:
                used = min(ea, balance)
                balance -= used
                extra_used += used
        
        # Step 4: principal
        is_last = (i == count - 1)
        if is_last:
            princ = balance
        else:
            princ = min(reg_principal, balance)
        balance -= princ
        
        result.append({
            "date": date_str(pdate),
            "extra": extra_used,
            "interest": interest,
            "principal": princ,
            "balance": balance
        })
        
        prev_pay_date = pdate
        
        if balance == 0:
            break
    
    return result
