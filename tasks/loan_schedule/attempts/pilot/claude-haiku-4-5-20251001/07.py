from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_EVEN
import json

def solve(data):
    principal = Decimal(data["principal"])
    rate = Decimal(data["rate"])
    start = datetime.strptime(data["start"], "%Y-%m-%d").date()
    first_due = datetime.strptime(data["first_due"], "%Y-%m-%d").date()
    every = data["every"]
    count = data["count"]
    holidays = set(datetime.strptime(d, "%Y-%m-%d").date() for d in data["holidays"])
    extras = [(datetime.strptime(e["date"], "%Y-%m-%d").date(), Decimal(e["amount"])) for e in data["extras"]]
    extras.sort()
    
    def is_working_day(date):
        return date.weekday() < 5 and date not in holidays
    
    def get_payment_date(due_date):
        if is_working_day(due_date):
            return due_date
        
        # Try next working day
        next_date = due_date + timedelta(days=1)
        while not is_working_day(next_date):
            next_date += timedelta(days=1)
        
        # If in different month, use last working day before due date
        if next_date.month != due_date.month or next_date.year != due_date.year:
            prev_date = due_date - timedelta(days=1)
            while not is_working_day(prev_date):
                prev_date -= timedelta(days=1)
            return prev_date
        
        return next_date
    
    def count_interest_days(date1, date2):
        y1, m1, d1 = date1.year, date1.month, date1.day
        y2, m2, d2 = date2.year, date2.month, date2.day
        
        # Check if date1 is last day of month
        next_day = date1 + timedelta(days=1)
        if next_day.month != date1.month:
            d1 = 30
        
        # Adjust d2 if needed
        if d2 == 31 and d1 == 30:
            d2 = 30
        
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
    
    def add_months(date, months):
        month = date.month + months
        year = date.year
        while month > 12:
            month -= 12
            year += 1
        
        # Handle day overflow
        day = date.day
        while True:
            try:
                return date.replace(year=year, month=month, day=day)
            except ValueError:
                day -= 1
    
    regular_principal = (principal / count).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    balance = principal
    schedule = []
    previous_payment_date = start
    extra_idx = 0
    
    for payment_num in range(1, count + 1):
        due_date = add_months(first_due, (payment_num - 1) * every)
        payment_date = get_payment_date(due_date)
        
        # Step 1: Apply extras before this payment date
        extra_applied = Decimal(0)
        while extra_idx < len(extras) and extras[extra_idx][0] < payment_date:
            amount = extras[extra_idx][1]
            used = min(amount, max(balance, Decimal(0)))
            balance -= used
            extra_applied += used
            extra_idx += 1
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(previous_payment_date, due_date)
        interest = (balance * rate / Decimal(10000) * interest_days / Decimal(360))
        interest = interest.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        balance += interest
        
        # Step 3: Apply extras on this payment date
        while extra_idx < len(extras) and extras[extra_idx][0] == payment_date:
            amount = extras[extra_idx][1]
            used = min(amount, max(balance, Decimal(0)))
            balance -= used
            extra_applied += used
            extra_idx += 1
        
        # Step 4: Apply principal
        if payment_num == count:
            principal_part = max(balance, Decimal(0))
        else:
            principal_part = min(regular_principal, max(balance, Decimal(0)))
        balance -= principal_part
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(extra_applied),
            "interest": int(interest),
            "principal": int(principal_part),
            "balance": int(balance)
        })
        
        if balance <= 0:
            break
        
        previous_payment_date = due_date
    
    return schedule
