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
    
    # Calculate regular principal per payment
    regular_principal = (principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    def is_working_day(date):
        return date.weekday() < 5 and date not in holidays
    
    def get_payment_date(due_date):
        if is_working_day(due_date):
            return due_date
        
        # Try next working day
        candidate = due_date + timedelta(days=1)
        while not is_working_day(candidate):
            candidate += timedelta(days=1)
        
        # Check if in different month
        if candidate.month != due_date.month or candidate.year != due_date.year:
            # Use last working day before due_date
            candidate = due_date - timedelta(days=1)
            while not is_working_day(candidate):
                candidate -= timedelta(days=1)
            return candidate
        
        return candidate
    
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
        
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
    
    schedule = []
    balance = principal
    prev_payment_date = start
    extra_idx = 0
    
    for payment_num in range(1, count + 1):
        # Calculate due date
        months_offset = (payment_num - 1) * every
        due_year = first_due.year + months_offset // 12
        due_month = first_due.month + months_offset % 12
        if due_month > 12:
            due_year += 1
            due_month -= 12
        
        due_day = first_due.day
        # Handle short months
        if due_month == 2:
            max_day = 29 if due_year % 4 == 0 and (due_year % 100 != 0 or due_year % 400 == 0) else 28
            due_day = min(due_day, max_day)
        elif due_month in [4, 6, 9, 11]:
            due_day = min(due_day, 30)
        
        due_date = datetime(due_year, due_month, due_day).date()
        payment_date = get_payment_date(due_date)
        
        # Step 1: Extra payments before this payment date
        total_extra = Decimal(0)
        while extra_idx < len(extras) and extras[extra_idx][0] < payment_date:
            extra_amount = extras[extra_idx][1]
            used = min(extra_amount, balance)
            balance -= used
            total_extra += used
            extra_idx += 1
        
        if balance <= 0:
            balance = Decimal(0)
            schedule.append({
                "date": payment_date.strftime("%Y-%m-%d"),
                "extra": int(total_extra),
                "interest": 0,
                "principal": 0,
                "balance": 0
            })
            break
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(prev_payment_date, due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(interest_days) / Decimal(360)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_EVEN
        )
        balance += interest
        
        # Step 3: Extra payments on this payment date
        while extra_idx < len(extras) and extras[extra_idx][0] == payment_date:
            extra_amount = extras[extra_idx][1]
            used = min(extra_amount, balance)
            balance -= used
            total_extra += used
            extra_idx += 1
        
        # Step 4: Principal payment
        if payment_num == count:
            principal_payment = balance
        else:
            principal_payment = min(regular_principal, balance)
        
        balance -= principal_payment
        balance = max(balance, Decimal(0))
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(total_extra),
            "interest": int(interest),
            "principal": int(principal_payment),
            "balance": int(balance)
        })
        
        prev_payment_date = payment_date
        
        if balance == 0:
            break
    
    return schedule
