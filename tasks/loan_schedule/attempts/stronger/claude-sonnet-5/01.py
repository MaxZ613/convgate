from datetime import date, timedelta
from fractions import Fraction

def solve(data):
    principal = data["principal"]
    rate = data["rate"]
    start = date.fromisoformat(data["start"])
    first_due = date.fromisoformat(data["first_due"])
    every = data["every"]
    count = data["count"]
    holidays = set(date.fromisoformat(h) for h in data["holidays"])
    extras_in = data["extras"]

    def add_months(d, months):
        total = d.year * 12 + (d.month - 1) + months
        y = total // 12
        m = total % 12 + 1
        return y, m

    def last_day_of_month(y, m):
        if m == 12:
            ny, nm = y + 1, 1
        else:
            ny, nm = y, m + 1
        return (date(ny, nm, 1) - timedelta(days=1)).day

    day_of_month = first_due.day

    def due_date(n):
        # n is 1-indexed payment number
        months = (n - 1) * every
        y, m = add_months(first_due, months)
        ld = last_day_of_month(y, m)
        d = min(day_of_month, ld)
        return date(y, m, d)

    def is_working_day(d):
        if d.weekday() >= 5:
            return False
        if d in holidays:
            return False
        return True

    def payment_date(due):
        if is_working_day(due):
            return due
        # next working day after due
        d = due + timedelta(days=1)
        while not is_working_day(d):
            d += timedelta(days=1)
        if d.month != due.month or d.year != due.year:
            # go to last working day before due
            d2 = due - timedelta(days=1)
            while not is_working_day(d2):
                d2 -= timedelta(days=1)
            return d2
        return d

    def interest_days(d1, d2):
        y1, m1, dd1 = d1.year, d1.month, d1.day
        y2, m2, dd2 = d2.year, d2.month, d2.day

        # check if d1 is last day of its month
        ld1 = last_day_of_month(y1, m1)
        if dd1 == ld1:
            dd1 = 30

        if dd2 == 31 and dd1 == 30:
            dd2 = 30

        return 360 * (y2 - y1) + 30 * (m2 - m1) + (dd2 - dd1)

    def round_half_even_cents(frac):
        # frac is a Fraction representing cents amount (could be non-integer)
        # round to nearest integer, half to even
        num = frac.numerator
        den = frac.denominator
        q, r = divmod(num, den)
        # r/den is fractional part, 0 <= r < den (since den > 0)
        twice_r = 2 * r
        if twice_r < den:
            return q
        elif twice_r > den:
            return q + 1
        else:
            # exactly half
            if q % 2 == 0:
                return q
            else:
                return q + 1

    # Compute due dates and payment dates for all payments
    due_dates = [due_date(n) for n in range(1, count + 1)]
    pay_dates = [payment_date(dd) for dd in due_dates]

    # regular principal part
    regular_principal = principal // count  # floor division, principal and count positive

    # prepare extras: list of (date, amount), we'll consume them
    extras = [(date.fromisoformat(e["date"]), e["amount"]) for e in extras_in]
    # sort extras by date for processing
    extras.sort(key=lambda x: x[0])

    balance = principal
    results = []

    prev_payment_date = start  # for first payment, period for extras starts after start (exclusive) effectively "before start" doesn't count since extras dated later than start

    extra_idx = 0
    n_extras = len(extras)

    period_start_due = start  # due date before this payment, for interest calc; first payment: start

    for n in range(1, count + 1):
        this_due = due_dates[n - 1]
        this_pay_date = pay_dates[n - 1]

        # Step 1: extras dated after previous payment date and before this payment date
        # For first payment: all extras dated before this payment date
        extra_sum = 0
        if n == 1:
            lower_bound = None  # no lower bound, but extras are all > start anyway
        else:
            lower_bound = pay_dates[n - 2]

        # collect extras satisfying condition in step1: date < this_pay_date and (n==1 or date > lower_bound)
        i = 0
        remaining_extras = []
        for (ed, amt) in extras:
            if ed < this_pay_date and (n == 1 or ed > lower_bound):
                # apply to balance, up to what's owed
                use = min(amt, balance)
                balance -= use
                extra_sum += use
                # if amount exceeds balance, the rest is ignored (not reused later)
            else:
                remaining_extras.append((ed, amt))
        extras = remaining_extras

        # Step 2: interest on balance for the period
        period_end = this_due
        days = interest_days(period_start_due, period_end)
        # interest = balance * rate / 10000 * days / 360
        interest_frac = Fraction(balance) * Fraction(rate, 10000) * Fraction(days, 360)
        # convert to cents - already in cents since balance is in cents
        interest_amt = round_half_even_cents(interest_frac)

        # Step 3: extras dated on this payment date
        remaining_extras2 = []
        for (ed, amt) in extras:
            if ed == this_pay_date:
                use = min(amt, balance)
                balance -= use
                extra_sum += use
            else:
                remaining_extras2.append((ed, amt))
        extras = remaining_extras2

        # Step 4: principal part
        if n == count:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        balance -= principal_part

        results.append({
            "date": this_pay_date.isoformat(),
            "extra": extra_sum,
            "interest": interest_amt,
            "principal": principal_part,
            "balance": balance
        })

        period_start_due = this_due

        if balance == 0:
            break

    return results
