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
    extras = sorted(
        [(datetime.strptime(e["date"], "%Y-%m-%d").date(), Decimal(e["amount"])) for e in data["extras"]],
        key=lambda x: x[0]
    )
    
    def is_working_day(date):
        return date.weekday() < 5 and date not in holidays
    
    def get_payment_date(due_date):
        if is_working_day(due_date):
            return due_date
        
        # Try next working day
        next_date = due_date + timedelta(days=1)
        while not is_working_day(next_date):
            next_date += timedelta(days=1)
        
        # Check if next_date is in a different month
        if next_date.month != due_date.month or next_date.year != due_date.year:
            # Use last working day before due_date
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
        if next_day.month != date1.month or next_day.year != date1.year:
            d1 = 30
        
        # Check if d2 is 31 and d1 is 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
    
    def calculate_interest(balance, days):
        interest = balance * rate / 10000 * days / 360
        return interest.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    regular_principal = (principal / count).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    balance = principal
    schedule = []
    previous_payment_date = start
    extra_idx = 0
    
    for payment_num in range(1, count + 1):
        # Calculate due date
        months_offset = (payment_num - 1) * every
        due_year = first_due.year + (first_due.month + months_offset - 1) // 12
        due_month = (first_due.month + months_offset - 1) % 12 + 1
        due_day = first_due.day
        
        # Handle short months
        if due_month == 2:
            last_day = 29 if due_year % 4 == 0 and (due_year % 100 != 0 or due_year % 400 == 0) else 28
            due_day = min(due_day, last_day)
        elif due_month in [4, 6, 9, 11]:
            due_day = min(due_day, 30)
        
        due_date = datetime(due_year, due_month, due_day).date()
        payment_date = get_payment_date(due_date)
        
        # Step 1: Extra payments before this payment date
        extra_used = Decimal(0)
        while extra_idx < len(extras) and extras[extra_idx][0] < payment_date:
            amount = min(extras[extra_idx][1], balance)
            balance -= amount
            extra_used += amount
            extra_idx += 1
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(previous_payment_date, due_date)
        interest = calculate_interest(balance, interest_days)
        
        # Step 3: Extra payments on this payment date
        while extra_idx < len(extras) and extras[extra_idx][0] == payment_date:
            amount = min(extras[extra_idx][1], balance)
            balance -= amount
            extra_used += amount
            extra_idx += 1
        
        # Step 4: Principal
        principal_part = regular_principal if payment_num < count else balance
        principal_part = min(principal_part, balance)
        balance -= principal_part
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(extra_used),
            "interest": int(interest),
            "principal": int(principal_part),
            "balance": int(balance)
        })
        
        previous_payment_date = payment_date
        
        if balance <= 0:
            break
    
    return schedule
