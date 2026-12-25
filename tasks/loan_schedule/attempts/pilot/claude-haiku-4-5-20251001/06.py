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
    
    balance = principal
    schedule = []
    previous_payment_date = start
    
    for payment_num in range(1, count + 1):
        # Calculate due date
        due_date = add_months(first_due, (payment_num - 1) * every)
        
        # Calculate payment date
        payment_date = get_payment_date(due_date, holidays)
        
        # Step 1: Apply extra payments before this payment date
        extra_before = Decimal(0)
        for extra_date in sorted(extras_by_date.keys()):
            if previous_payment_date < extra_date < payment_date:
                amount = extras_by_date[extra_date]
                used = min(amount, balance)
                balance -= used
                extra_before += used
        
        if balance <= 0:
            balance = Decimal(0)
            break
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(previous_payment_date, due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(interest_days) / Decimal(360)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        # Step 3: Apply extra payments on this payment date
        extra_on = Decimal(0)
        if payment_date in extras_by_date:
            amount = extras_by_date[payment_date]
            used = min(amount, balance)
            balance -= used
            extra_on += used
        
        if balance <= 0:
            balance = Decimal(0)
            schedule.append({
                "date": payment_date.strftime("%Y-%m-%d"),
                "extra": int(extra_before + extra_on),
                "interest": int(interest),
                "principal": 0,
                "balance": 0
            })
            break
        
        # Step 4: Apply principal
        if payment_num == count:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        
        balance -= principal_part
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(extra_before + extra_on),
            "interest": int(interest),
            "principal": int(principal_part),
            "balance": int(balance)
        })
        
        if balance <= 0:
            balance = Decimal(0)
            break
        
        previous_payment_date = payment_date
    
    return schedule

def add_months(date, months):
    month = date.month - 1 + months
    year = date.year + month // 12
    month = month % 12 + 1
    day = date.day
    
    # Handle day overflow for shorter months
    while True:
        try:
            return date.replace(year=year, month=month, day=day)
        except ValueError:
            day -= 1

def is_working_day(date, holidays):
    return date.weekday() < 5 and date not in holidays

def get_payment_date(due_date, holidays):
    if is_working_day(due_date, holidays):
        return due_date
    
    # Try next working day
    next_day = due_date + timedelta(days=1)
    while not is_working_day(next_day, holidays):
        next_day += timedelta(days=1)
    
    # Check if next working day is in different month
    if next_day.month != due_date.month:
        # Find last working day before due date
        prev_day = due_date - timedelta(days=1)
        while not is_working_day(prev_day, holidays):
            prev_day -= timedelta(days=1)
        return prev_day
    
    return next_day

def count_interest_days(date1, date2):
    y1, m1, d1 = date1.year, date1.month, date1.day
    y2, m2, d2 = date2.year, date2.month, date2.day
    
    # Check if date1 is last day of month
    next_day = date1 + timedelta(days=1)
    if next_day.month != date1.month:
        d1 = 30
    
    # Check if d2 is 31 and d1 is now 30
    if d2 == 31 and d1 == 30:
        d2 = 30
    
    days = 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
    return days
