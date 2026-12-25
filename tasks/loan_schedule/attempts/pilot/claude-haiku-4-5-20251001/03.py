import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_EVEN
from typing import Any

def solve(data: dict) -> list[dict]:
    principal = Decimal(data["principal"])
    rate = Decimal(data["rate"])
    start = datetime.strptime(data["start"], "%Y-%m-%d").date()
    first_due = datetime.strptime(data["first_due"], "%Y-%m-%d").date()
    every = data["every"]
    count = data["count"]
    holidays = set(datetime.strptime(d, "%Y-%m-%d").date() for d in data["holidays"])
    extras = data.get("extras", [])
    
    # Sort extras by date
    extras_sorted = sorted(extras, key=lambda x: datetime.strptime(x["date"], "%Y-%m-%d").date())
    
    # Calculate regular principal part
    regular_principal = (principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    balance = principal
    schedule = []
    previous_payment_date = start
    
    def is_working_day(date):
        # Check if it's a weekend (Saturday=5, Sunday=6)
        if date.weekday() >= 5:
            return False
        if date in holidays:
            return False
        return True
    
    def get_payment_date(due_date):
        # If due_date is a working day, return it
        if is_working_day(due_date):
            return due_date
        
        # Find next working day
        next_date = due_date + timedelta(days=1)
        while not is_working_day(next_date):
            next_date += timedelta(days=1)
        
        # If next_date is in a different month, use last working day before due_date
        if next_date.month != due_date.month or next_date.year != due_date.year:
            last_working = due_date - timedelta(days=1)
            while not is_working_day(last_working):
                last_working -= timedelta(days=1)
            return last_working
        
        return next_date
    
    def count_interest_days(date1, date2):
        # date1 and date2 are date objects
        y1, m1, d1 = date1.year, date1.month, date1.day
        y2, m2, d2 = date2.year, date2.month, date2.day
        
        # Check if date1 is last day of month
        if d1 == 31 or (d1 == 30 and m1 in [4, 6, 9, 11]) or (d1 == 29 and m1 == 2) or (d1 == 28 and m1 == 2):
            d1 = 30
        
        # Check if date2 is 31 and d1 is 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        
        days = 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
        return days
    
    for payment_num in range(1, count + 1):
        # Calculate due date
        months_offset = (payment_num - 1) * every
        due_year = first_due.year + (first_due.month + months_offset - 1) // 12
        due_month = ((first_due.month + months_offset - 1) % 12) + 1
        due_day = first_due.day
        
        # Handle day overflow
        while True:
            try:
                due_date = datetime(due_year, due_month, due_day).date()
                break
            except ValueError:
                due_day -= 1
        
        payment_date = get_payment_date(due_date)
        
        # Step 1: Apply extra payments before payment date
        extra_used = Decimal(0)
        for extra in extras_sorted:
            extra_date = datetime.strptime(extra["date"], "%Y-%m-%d").date()
            if previous_payment_date < extra_date < payment_date:
                amount = Decimal(extra["amount"])
                used = min(amount, balance)
                balance -= used
                extra_used += used
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(first_due if payment_num == 1 else previous_due_date, due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(interest_days) / Decimal(360)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        balance += interest
        
        # Step 3: Apply extra payments on payment date
        for extra in extras_sorted:
            extra_date = datetime.strptime(extra["date"], "%Y-%m-%d").date()
            if extra_date == payment_date:
                amount = Decimal(extra["amount"])
                used = min(amount, balance)
                balance -= used
                extra_used += used
        
        # Step 4: Apply principal
        if payment_num == count:
            principal_payment = balance
        else:
            principal_payment = min(regular_principal, balance)
        
        balance -= principal_payment
        balance = max(balance, Decimal(0))
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(extra_used),
            "interest": int(interest),
            "principal": int(principal_payment),
            "balance": int(balance)
        })
        
        previous_payment_date = payment_date
        previous_due_date = due_date
        
        if balance == 0:
            break
    
    return schedule
