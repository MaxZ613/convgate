def solve(data):
    from datetime import date, timedelta
    from decimal import Decimal, ROUND_HALF_EVEN

    principal = data["principal"]
    rate = data["rate"]
    start = date.fromisoformat(data["start"])
    first_due = date.fromisoformat(data["first_due"])
    every = data["every"]
    count = data["count"]
    holidays = set(date.fromisoformat(h) for h in data["holidays"])
    extras_in = data["extras"]

    def add_months(d, months):
        y = d.year
        m = d.month + months
        y += (m - 1) // 12
        m = (m - 1) % 12 + 1
        return y, m

    def last_day_of_month(y, m):
        if m == 12:
            ny, nm = y+1, 1
        else:
            ny, nm = y, m+1
        return (date(ny, nm, 1) - timedelta(days=1)).day

    # due dates
    due_dates = []
    day = first_due.day
    for n in range(count):
        y, m = add_months(first_due, n * every)
        ld = last_day_of_month(y, m)
        dd = day if day <= ld else ld
        due_dates.append(date(y, m, dd))

    def is_working_day(d):
        if d.weekday() >= 5:
            return False
        if d in holidays:
            return False
        return True

    def next_working_day(d):
        nd = d
        while not is_working_day(nd):
            nd += timedelta(days=1)
        return nd

    def prev_working_day(d):
        pd = d
        while not is_working_day(pd):
            pd -= timedelta(days=1)
        return pd

    def payment_date(due):
        if is_working_day(due):
            return due
        nxt = next_working_day(due)
        if nxt.month != due.month or nxt.year != due.year:
            return prev_working_day(due)
        return nxt

    pay_dates = [payment_date(d) for d in due_dates]

    # interest days calculation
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

    # regular principal part
    regular_principal = (principal * 100 // count) 
    # principal is in cents already (int), compute division rounded down to whole cent
    # principal is already in cents (integer), dividing by count rounded down
    regular_principal = principal // count

    extras_sorted = sorted(extras_in, key=lambda e: e["date"])
    extras_list = [(date.fromisoformat(e["date"]), e["amount"]) for e in extras_sorted]
    extras_list.sort(key=lambda x: x[0])

    def calc_interest(balance, days):
        # interest = balance * rate / 10000 * days / 360
        num = Decimal(balance) * Decimal(rate) * Decimal(days)
        den = Decimal(10000) * Decimal(360)
        val = num / den
        val = val.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN)
        return int(val)

    balance = principal
    result = []

    prev_due = start
    prev_pay_date = start  # for first payment, "before previous payment date" effectively start

    extra_idx = 0
    n_extras = len(extras_list)

    for i in range(count):
        due = due_dates[i]
        pdate = pay_dates[i]

        # Step 1: extras dated after previous payment date and before this payment date
        # For first payment: extras dated before its payment date (i.e., <= pdate - 1 day essentially "before")
        extra_used_step1 = 0
        if i == 0:
            # all extra payments dated before pdate
            lower_bound = None  # no lower bound (strictly before pdate)
            for idx in range(extra_idx, n_extras):
                ed, amt = extras_list[idx]
                if ed < pdate:
                    use = min(amt, balance)
                    balance -= use
                    extra_used_step1 += use
                else:
                    break
        else:
            prev_pdate = pay_dates[i-1]
            for idx in range(extra_idx, n_extras):
                ed, amt = extras_list[idx]
                if ed > prev_pdate and ed < pdate:
                    use = min(amt, balance)
                    balance -= use
                    extra_used_step1 += use
                else:
                    break

        # advance extra_idx past what we consumed (those strictly before pdate condition used)
        # Need careful index advancing - recompute which extras were consumed by position
        # Let's redo using explicit index tracking instead of break logic above with side effects already applied.
        
        # Step 2: interest
        if i == 0:
            period_start = start
        else:
            period_start = due_dates[i-1]
        days = interest_days(period_start, due)
        interest_amt = calc_interest(balance, days)

        # Step 3: extras dated on this payment date
        extra_used_step3 = 0
        # find extras with ed == pdate, starting from current extra_idx (need correct pointer)
        # We'll handle pointer properly below by reworking extra consumption using a single pass with index.

        result.append({
            "pdate": pdate,
            "interest": interest_amt,
            "balance_before_principal": balance,
            "extra_step1": extra_used_step1,
        })

    # The above loop has pointer issues; rewrite cleanly below.

    # Clean reimplementation
    balance = principal
    result = []
    extra_idx = 0
    n_extras = len(extras_list)
    prev_pdate = None

    for i in range(count):
        due = due_dates[i]
        pdate = pay_dates[i]

        extra_total = 0

        # Step 1
        if i == 0:
            while extra_idx < n_extras and extras_list[extra_idx][0] < pdate:
                ed, amt = extras_list[extra_idx]
                use = min(amt, balance)
                balance -= use
                extra_total += use
                extra_idx += 1
        else:
            while extra_idx < n_extras and extras_list[extra_idx][0] > prev_pdate and extras_list[extra_idx][0] < pdate:
                ed, amt = extras_list[extra_idx]
                use = min(amt, balance)
                balance -= use
                extra_total += use
                extra_idx += 1

        # Step 2: interest
        if i == 0:
            period_start = start
        else:
            period_start = due_dates[i-1]
        days = interest_days(period_start, due)
        interest_amt = calc_interest(balance, days)

        # Step 3: extras dated exactly on pdate
        while extra_idx < n_extras and extras_list[extra_idx][0] == pdate:
            ed, amt = extras_list[extra_idx]
            use = min(amt, balance)
            balance -= use
            extra_total += use
            extra_idx += 1

        # Step 4: principal part
        if i == count - 1:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        balance -= principal_part

        result.append({
            "date": pdate.isoformat(),
            "extra": extra_total,
            "interest": interest_amt,
            "principal": principal_part,
            "balance": balance
        })

        prev_pdate = pdate

        if balance == 0:
            break

    return result
