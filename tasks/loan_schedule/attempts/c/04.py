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
    
    # Calculate regular principal per payment
    regular_principal = (principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    # Helper: check if date is a working day
    def is_working_day(d):
        return d.weekday() < 5 and d not in holidays
    
    # Helper: get payment date from due date
    def get_payment_date(due_date):
        if is_working_day(due_date):
            return due_date
        
        # Try next working day
        next_day = due_date + timedelta(days=1)
        while next_day.month == due_date.month:
            if is_working_day(next_day):
                return next_day
            next_day += timedelta(days=1)
        
        # If we moved to next month, use last working day of due month
        last_day = due_date.replace(day=1) - timedelta(days=1)
        while last_day >= due_date:
            if is_working_day(last_day):
                return last_day
            last_day -= timedelta(days=1)
        
        return due_date
    
    # Helper: calculate due date for payment n (1-indexed)
    def get_due_date(n):
        from dateutil.relativedelta import relativedelta
        target = first_due + relativedelta(months=(n - 1) * every)
        # Handle month too short
        while target.month != first_due.month or target.day != first_due.day:
            target = target.replace(day=target.day - 1) if target.day > 1 else (target.replace(day=1) - timedelta(days=1))
            if target.day == 1 and target.month == (first_due.month - 1 if first_due.month > 1 else 12):
                break
        return target
    
    # Simpler due date calculation
    def get_due_date_v2(n):
        year = first_due.year
        month = first_due.month
        day = first_due.day
        
        total_months = (n - 1) * every
        month += total_months
        year += (month - 1) // 12
        month = ((month - 1) % 12) + 1
        
        # Handle day overflow
        while True:
            try:
                return datetime(year, month, day).date()
            except ValueError:
                day -= 1
    
    schedule = []
    balance = principal
    prev_payment_date = start
    extra_idx = 0
    
    for payment_num in range(1, count + 1):
        due_date = get_due_date_v2(payment_num)
        payment_date = get_payment_date(due_date)
        
        # Step 1: Extra payments before this payment date
        extra_used = Decimal(0)
        while extra_idx < len(extras) and extras[extra_idx][0] < payment_date:
            amount = min(extras[extra_idx][1], balance)
            extra_used += amount
            balance -= amount
            extra_idx += 1
        
        # Step 2: Calculate interest
        prev_due = start if payment_num == 1 else get_due_date_v2(payment_num - 1)
        days = calculate_interest_days(prev_due, due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(days) / Decimal(360)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        balance += interest
        
        # Step 3: Extra payments on this payment date
        while extra_idx < len(extras) and extras[extra_idx][0] == payment_date:
            amount = min(extras[extra_idx][1], balance)
            extra_used += amount
            balance -= amount
            extra_idx += 1
        
        # Step 4: Principal payment
        if payment_num == count:
            principal_payment = balance
        else:
            principal_payment = min(regular_principal, balance)
        
        balance -= principal_payment
        balance = balance.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(extra_used),
            "interest": int(interest),
            "principal": int(principal_payment),
            "balance": int(balance)
        })
        
        if balance <= 0:
            break
        
        prev_payment_date = payment_date
    
    return schedule

def calculate_interest_days(d1, d2):
    y1, m1, day1 = d1.year, d1.month, d1.day
    y2, m2, day2 = d2.year, d2.month, d2.day
    
    # Step 1: Check if d1 is last day of month
    next_day = d1 + timedelta(days=1)
    if next_day.month != d1.month:
        day1 = 30
    
    # Step 2: Check d2
    if day2 == 31 and day1 == 30:
        day2 = 30
    
    # Step 3: Calculate days
    days = 360 * (y2 - y1) + 30 * (m2 - m1) + (day2 - day1)
    return days
