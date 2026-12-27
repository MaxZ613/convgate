def solve(data):
    from datetime import date, timedelta
    from decimal import Decimal, ROUND_HALF_EVEN

    def parse(s):
        y, m, d = map(int, s.split('-'))
        return date(y, m, d)

    def fmt(dt):
        return dt.strftime('%Y-%m-%d')

    def add_months_clamped(base_date, months):
        y = base_date.year
        m = base_date.month
        d = base_date.day
        total = (y * 12 + (m - 1)) + months
        ny = total // 12
        nm = total % 12 + 1
        # last day of ny, nm
        if nm == 12:
            last_day = (date(ny + 1, 1, 1) - timedelta(days=1)).day
        else:
            last_day = (date(ny, nm + 1, 1) - timedelta(days=1)).day
        nd = min(d, last_day)
        return date(ny, nm, nd)

    holidays = set(parse(s) for s in data.get('holidays', []))

    def is_working(d):
        if d.weekday() >= 5:
            return False
        if d in holidays:
            return False
        return True

    def next_working(d):
        cur = d
        while not is_working(cur):
            cur = cur + timedelta(days=1)
        return cur

    def prev_working(d):
        cur = d
        while not is_working(cur):
            cur = cur - timedelta(days=1)
        return cur

    def payment_date(due):
        if is_working(due):
            return due
        nw = next_working(due)
        if nw.month != due.month or nw.year != due.year:
            return prev_working(due)
        return nw

    principal = data['principal']
    rate = data['rate']
    start = parse(data['start'])
    first_due = parse(data['first_due'])
    every = data['every']
    count = data['count']
    extras = data.get('extras', [])

    # parse extras
    extra_list = []
    for e in extras:
        extra_list.append((parse(e['date']), e['amount']))

    # compute due dates
    due_dates = []
    for n in range(1, count + 1):
        months_offset = (n - 1) * every
        dd = add_months_clamped(first_due, months_offset)
        due_dates.append(dd)

    # compute payment dates
    pay_dates = [payment_date(dd) for dd in due_dates]

    # interest days function
    def interest_days(d1, d2):
        y1, m1, dd1 = d1.year, d1.month, d1.day
        y2, m2, dd2 = d2.year, d2.month, d2.day

        # check if d1 is last day of its month
        if m1 == 12:
            last_of_month1 = date(y1 + 1, 1, 1) - timedelta(days=1)
        else:
            last_of_month1 = date(y1, m1 + 1, 1) - timedelta(days=1)
        if dd1 == last_of_month1.day:
            dd1 = 30

        if dd2 == 31 and dd1 == 30:
            dd2 = 30

        days = 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)
        return days

    regular_principal = Decimal(principal) / Decimal(count)
    regular_principal = regular_principal.to_integral_value(rounding='ROUND_FLOOR')
    regular_principal = int(regular_principal)

    rate_dec = Decimal(rate)

    balance = principal
    results = []

    prev_payment_date = start  # for first payment: extras dated before pay_dates[0]
    prev_due_date = start  # for interest period start

    extras_used = [False] * len(extra_list)

    for n in range(1, count + 1):
        due = due_dates[n - 1]
        pdate = pay_dates[n - 1]

        # Step 1: extras after previous payment date and before this payment date
        # for first payment: all extras dated before its payment date
        extra_sum = 0
        if n == 1:
            # extras dated before pdate
            for i, (edate, amt) in enumerate(extra_list):
                if not extras_used[i] and edate < pdate:
                    use = min(amt, balance)
                    balance -= use
                    extra_sum += use
                    extras_used[i] = True
        else:
            for i, (edate, amt) in enumerate(extra_list):
                if not extras_used[i] and prev_payment_date < edate < pdate:
                    use = min(amt, balance)
                    balance -= use
                    extra_sum += use
                    extras_used[i] = True

        # Step 2: interest on balance left, for whole period from prev_due_date to due
        period_start = start if n == 1 else due_dates[n - 2]
        days = interest_days(period_start, due)
        # interest = balance * rate / 10000 * days / 360
        interest_exact = Decimal(balance) * rate_dec / Decimal(10000) * Decimal(days) / Decimal(360)
        interest = interest_exact.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN)
        interest = int(interest)

        # Step 3: extras dated on this payment date
        for i, (edate, amt) in enumerate(extra_list):
            if not extras_used[i] and edate == pdate:
                use = min(amt, balance)
                balance -= use
                extra_sum += use
                extras_used[i] = True

        # Step 4: principal part
        if n == count:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)

        balance -= principal_part

        results.append({
            "date": fmt(pdate),
            "extra": extra_sum,
            "interest": interest,
            "principal": principal_part,
            "balance": balance
        })

        prev_payment_date = pdate
        prev_due_date = due

        if balance == 0:
            break

    return results
