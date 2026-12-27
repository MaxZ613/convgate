def solve(data):
    from datetime import date, timedelta
    from decimal import Decimal, ROUND_HALF_EVEN
    import calendar

    principal = data["principal"]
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

    start = parse_date(start_str)
    first_due = parse_date(first_due_str)
    holiday_dates = set(parse_date(h) for h in holidays)
    
    extras = [(parse_date(e["date"]), e["amount"]) for e in extras_raw]
    extras.sort(key=lambda x: x[0])

    def is_working_day(d):
        return d.weekday() < 5 and d not in holiday_dates

    def last_day_of_month(y, m):
        return calendar.monthrange(y, m)[1]

    def add_months(d, months):
        y = d.year
        m = d.month
        day = d.day
        m += months
        while m > 12:
            m -= 12
            y += 1
        last = last_day_of_month(y, m)
        day = min(day, last)
        return date(y, m, day)

    def payment_date(due):
        if is_working_day(due):
            return due
        # Try next working day
        d = due + timedelta(days=1)
        while not is_working_day(d):
            d += timedelta(days=1)
        if d.month == due.month:
            return d
        # Next working day is in another month, go backwards
        d = due - timedelta(days=1)
        while not is_working_day(d):
            d -= timedelta(days=1)
        return d

    def interest_days(date1, date2):
        y1, m1, d1 = date1.year, date1.month, date1.day
        y2, m2, d2 = date2.year, date2.month, date2.day
        # Step 1: if date1 is last day of its month, set d1=30
        if d1 == last_day_of_month(y1, m1):
            d1 = 30
        # Step 2: if d2==31 and d1==30, set d2=30
        if d2 == 31 and d1 == 30:
            d2 = 30
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)

    def calc_interest(balance, rate_bp, days):
        # balance * rate / 10000 * days / 360, rounded half-even
        result = Decimal(balance) * Decimal(rate_bp) / Decimal(10000) * Decimal(days) / Decimal(360)
        return int(result.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))

    reg_principal = principal // count
    balance = principal
    
    # Build due dates and payment dates
    due_dates = []
    pay_dates = []
    for n in range(1, count + 1):
        due = add_months(first_due, (n - 1) * every)
        due_dates.append(due)
        pay_dates.append(payment_date(due))

    result = []
    prev_pay_date = start  # for extra payment filtering
    prev_due = start       # for interest period start

    for i in range(count):
        due = due_dates[i]
        pay = pay_dates[i]
        is_last = (i == count - 1)

        # Step 1: extras dated after prev_pay_date and before this pay_date
        extra_total = 0
        for (ed, ea) in extras:
            if ed > prev_pay_date and ed < pay:
                used = min(ea, balance)
                balance -= used
                extra_total += used

        # Step 2: interest on current balance for period prev_due -> due
        days = interest_days(prev_due, due)
        interest = calc_interest(balance, rate, days)

        # Step 3: extras dated on this pay_date
        for (ed, ea) in extras:
            if ed == pay:
                used = min(ea, balance)
                balance -= used
                extra_total += used

        # Step 4: principal
        if is_last:
            princ = balance
        else:
            princ = min(reg_principal, balance)
        balance -= princ

        result.append({
            "date": pay.isoformat(),
            "extra": extra_total,
            "interest": interest,
            "principal": princ,
            "balance": balance
        })

        prev_pay_date = pay
        prev_due = due

        if balance == 0:
            break

    return result
