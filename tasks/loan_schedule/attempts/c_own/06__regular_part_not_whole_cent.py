import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_EVEN

def solve(data):
    principal = Decimal(data["principal"])
    rate = Decimal(data["rate"])
    start = datetime.strptime(data["start"], "%Y-%m-%d").date()
    first_due = datetime.strptime(data["first_due"], "%Y-%m-%d").date()
    every = data["every"]
    count = data["count"]
    holidays = set(datetime.strptime(d, "%Y-%m-%d").date() for d in data["holidays"])
    extras = data["extras"]
    
    # Sort extras by date
    extras_by_date = {}
    for extra in extras:
        date = datetime.strptime(extra["date"], "%Y-%m-%d").date()
        if date not in extras_by_date:
            extras_by_date[date] = Decimal(0)
        extras_by_date[date] += Decimal(extra["amount"])
    
    regular_principal = (principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    def is_working_day(date):
        return date.weekday() < 5 and date not in holidays
    
    def get_payment_date(due_date):
        if is_working_day(due_date):
            return due_date
        
        # Try next working day, but check if it goes into another month
        next_date = due_date
        while not is_working_day(next_date):
            next_date += timedelta(days=1)
        
        if next_date.month != due_date.month or next_date.year != due_date.year:
            # Next working day is in another month, use last working day before due date
            prev_date = due_date
            while not is_working_day(prev_date):
                prev_date -= timedelta(days=1)
            return prev_date
        
        return next_date
    
    def add_months(date, months):
        month = date.month - 1 + months
        year = date.year + month // 12
        month = month % 12 + 1
        day = date.day
        
        # Handle day overflow for short months
        import calendar
        last_day = calendar.monthrange(year, month)[1]
        if day > last_day:
            day = last_day
        
        return datetime(year, month, day).date()
    
    def count_interest_days(date1, date2):
        y1, m1, d1 = date1.year, date1.month, date1.day
        y2, m2, d2 = date2.year, date2.month, date2.day
        
        # Check if date1 is last day of month
        import calendar
        if d1 == calendar.monthrange(y1, m1)[1]:
            d1 = 30
        
        # Check if d2 is 31 and d1 is 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        
        days = 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
        return days
    
    schedule = []
    balance = principal
    prev_payment_date = start
    
    for payment_num in range(1, count + 1):
        due_date = add_months(first_due, (payment_num - 1) * every)
        payment_date = get_payment_date(due_date)
        
        # Step 1: Extra payments before this payment date
        extra_used = Decimal(0)
        for extra_date in sorted(extras_by_date.keys()):
            if prev_payment_date < extra_date < payment_date:
                amount_to_use = min(extras_by_date[extra_date], balance)
                extra_used += amount_to_use
                balance -= amount_to_use
                extras_by_date[extra_date] -= amount_to_use
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(prev_due_date if payment_num > 1 else start, due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(interest_days) / Decimal(360)).quantize(
            Decimal("1"), rounding=ROUND_HALF_EVEN
        )
        
        # Step 3: Extra payments on this payment date
        if payment_date in extras_by_date:
            amount_to_use = min(extras_by_date[payment_date], balance)
            extra_used += amount_to_use
            balance -= amount_to_use
            extras_by_date[payment_date] -= amount_to_use
        
        # Step 4: Principal payment
        principal_payment = regular_principal if payment_num < count else balance
        principal_payment = min(principal_payment, balance)
        balance -= principal_payment
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(extra_used),
            "interest": int(interest),
            "principal": int(principal_payment),
            "balance": int(balance)
        })
        
        prev_payment_date = payment_date
        prev_due_date = due_date
        
        if balance <= 0:
            break
    
    return schedule
