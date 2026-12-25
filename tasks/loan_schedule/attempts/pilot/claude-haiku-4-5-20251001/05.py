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
    holidays = {datetime.strptime(d, "%Y-%m-%d").date() for d in data["holidays"]}
    extras_input = [(datetime.strptime(e["date"], "%Y-%m-%d").date(), Decimal(e["amount"])) for e in data["extras"]]
    extras_input.sort()
    
    # Calculate regular principal part
    regular_principal = (principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    balance = principal
    schedule = []
    payment_num = 1
    prev_payment_date = start
    extra_idx = 0
    
    while balance > 0 and payment_num <= count:
        # Calculate due date
        months_offset = (payment_num - 1) * every
        due_year = first_due.year + (first_due.month - 1 + months_offset) // 12
        due_month = (first_due.month - 1 + months_offset) % 12 + 1
        due_day = first_due.day
        
        # Handle day overflow for short months
        while True:
            try:
                due_date = datetime(due_year, due_month, due_day).date()
                break
            except ValueError:
                due_day -= 1
        
        # Calculate payment date (next working day if due_date is not working)
        payment_date = due_date
        
        # Check if due_date is a working day
        def is_working_day(d):
            return d.weekday() < 5 and d not in holidays
        
        if not is_working_day(payment_date):
            # Try next working days
            forward_date = payment_date + timedelta(days=1)
            while not is_working_day(forward_date):
                forward_date += timedelta(days=1)
            
            # Check if forward_date is in a different month
            if forward_date.month != payment_date.month or forward_date.year != payment_date.year:
                # Use last working day before due_date
                backward_date = payment_date - timedelta(days=1)
                while not is_working_day(backward_date):
                    backward_date -= timedelta(days=1)
                payment_date = backward_date
            else:
                payment_date = forward_date
        
        # Step 1: Apply extra payments before this payment date
        extra_before = Decimal(0)
        while extra_idx < len(extras_input) and extras_input[extra_idx][0] < payment_date:
            extra_amount = extras_input[extra_idx][1]
            used = min(extra_amount, balance)
            balance -= used
            extra_before += used
            extra_idx += 1
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(prev_payment_date if payment_num > 1 else start, due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(interest_days) / Decimal(360)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        # Step 3: Apply extra payments on this payment date
        extra_on_date = Decimal(0)
        while extra_idx < len(extras_input) and extras_input[extra_idx][0] == payment_date:
            extra_amount = extras_input[extra_idx][1]
            used = min(extra_amount, balance)
            balance -= used
            extra_on_date += used
            extra_idx += 1
        
        extra_total = extra_before + extra_on_date
        
        # Step 4: Apply principal
        if payment_num == count:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        
        balance -= principal_part
        
        # Ensure balance doesn't go negative
        balance = max(balance, Decimal(0))
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(extra_total),
            "interest": int(interest),
            "principal": int(principal_part),
            "balance": int(balance)
        })
        
        prev_payment_date = payment_date
        payment_num += 1
        
        if balance == 0:
            break
    
    return schedule

def count_interest_days(date1, date2):
    y1, m1, d1 = date1.year, date1.month, date1.day
    y2, m2, d2 = date2.year, date2.month, date2.day
    
    # Step 1: If date1 is last day of month, set d1 to 30
    if is_last_day_of_month(date1):
        d1 = 30
    
    # Step 2: If d2 is 31 and d1 is 30, set d2 to 30
    if d2 == 31 and d1 == 30:
        d2 = 30
    
    # Step 3: Calculate days
    days = 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
    return days

def is_last_day_of_month(date):
    if date.month == 12:
        next_month = datetime(date.year + 1, 1, 1).date()
    else:
        next_month = datetime(date.year, date.month + 1, 1).date()
    return date == next_month - timedelta(days=1)
