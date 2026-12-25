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
    extras_list = [(datetime.strptime(e["date"], "%Y-%m-%d").date(), Decimal(e["amount"])) for e in data["extras"]]
    extras_list.sort()
    
    regular_principal = (principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    def is_working_day(date):
        return date.weekday() < 5 and date not in holidays
    
    def get_payment_date(due_date):
        if is_working_day(due_date):
            return due_date
        
        # Try next working day
        next_date = due_date + timedelta(days=1)
        while not is_working_day(next_date):
            next_date += timedelta(days=1)
        
        # Check if next working day is in another month
        if next_date.month != due_date.month or next_date.year != due_date.year:
            # Go back to last working day before due date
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
        
        # Check if d2 is 31 and d1 is 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
    
    schedule = []
    balance = principal
    prev_payment_date = start
    extras_idx = 0
    
    for payment_num in range(1, count + 1):
        # Calculate due date
        months_offset = (payment_num - 1) * every
        year = first_due.year + months_offset // 12
        month = first_due.month + months_offset % 12
        if month > 12:
            year += 1
            month -= 12
        day = first_due.day
        
        # Handle short months
        while True:
            try:
                due_date = datetime(year, month, day).date()
                break
            except ValueError:
                day -= 1
        
        # Get payment date
        payment_date = get_payment_date(due_date)
        
        # Step 1: Extra payments before this payment date
        extra_used = Decimal(0)
        while extras_idx < len(extras_list):
            extra_date, extra_amount = extras_list[extras_idx]
            if extra_date >= payment_date:
                break
            if extra_date > prev_payment_date:
                extra_now = min(extra_amount, max(Decimal(0), balance))
                extra_used += extra_now
                balance -= extra_now
                extras_idx += 1
            else:
                extras_idx += 1
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(prev_due_date if payment_num > 1 else start, due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(interest_days) / Decimal(360)).quantize(Decimal("1"), rounding=ROUND_HALF_EVEN)
        
        # Step 3: Extra payments on this payment date
        while extras_idx < len(extras_list):
            extra_date, extra_amount = extras_list[extras_idx]
            if extra_date != payment_date:
                break
            extra_to_use = min(extra_amount, max(Decimal(0), balance))
            extra_used += extra_to_use
            balance -= extra_to_use
            extras_idx += 1
        
        # Step 4: Principal part
        if payment_num == count:
            principal_part = max(Decimal(0), balance)
        else:
            principal_part = min(regular_principal, max(Decimal(0), balance))
        balance -= principal_part
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(extra_used),
            "interest": int(interest),
            "principal": int(principal_part),
            "balance": int(max(Decimal(0), balance))
        })
        
        prev_payment_date = payment_date
        prev_due_date = due_date
        
        if balance <= 0:
            break
    
    return schedule
