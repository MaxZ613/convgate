from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_EVEN
import json

def solve(data):
    principal = Decimal(data["principal"])
    rate = Decimal(data["rate"])
    start_date = datetime.strptime(data["start"], "%Y-%m-%d").date()
    first_due = datetime.strptime(data["first_due"], "%Y-%m-%d").date()
    every = data["every"]
    count = data["count"]
    holidays = set(datetime.strptime(d, "%Y-%m-%d").date() for d in data["holidays"])
    extras = data.get("extras", [])
    
    # Sort extras by date
    extras_by_date = {}
    for extra in extras:
        date = datetime.strptime(extra["date"], "%Y-%m-%d").date()
        if date not in extras_by_date:
            extras_by_date[date] = Decimal(0)
        extras_by_date[date] += Decimal(extra["amount"])
    
    # Calculate regular principal part
    regular_principal = (principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    balance = principal
    result = []
    previous_payment_date = start_date
    
    def is_working_day(date):
        return date.weekday() < 5 and date not in holidays
    
    def get_payment_date(due_date):
        if is_working_day(due_date):
            return due_date
        
        # Try next working day
        next_day = due_date + timedelta(days=1)
        while next_day.month == due_date.month:
            if is_working_day(next_day):
                return next_day
            next_day += timedelta(days=1)
        
        # Next working day is in another month, use last working day before due_date
        prev_day = due_date - timedelta(days=1)
        while prev_day >= due_date.replace(day=1):
            if is_working_day(prev_day):
                return prev_day
            prev_day -= timedelta(days=1)
        
        return due_date
    
    def count_interest_days(date1, date2):
        y1, m1, d1 = date1.year, date1.month, date1.day
        y2, m2, d2 = date2.year, date2.month, date2.day
        
        # Check if date1 is last day of its month
        if d1 == (datetime(y1, m1 % 12 + 1 if m1 < 12 else 1, 1) - timedelta(days=1)).day:
            d1 = 30
        
        # Check if d2 is 31 and d1 is 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        
        days = 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
        return days
    
    for payment_num in range(1, count + 1):
        # Calculate due date
        months_offset = (payment_num - 1) * every
        due_year = first_due.year + (first_due.month + months_offset - 1) // 12
        due_month = (first_due.month + months_offset - 1) % 12 + 1
        due_day = first_due.day
        
        # Handle short months
        if due_day == 31:
            last_day = (datetime(due_year, due_month % 12 + 1 if due_month < 12 else 1, 1) - timedelta(days=1)).day
            due_day = min(31, last_day)
        elif due_day > 29:
            if due_month == 2:
                is_leap = (due_year % 4 == 0 and due_year % 100 != 0) or (due_year % 400 == 0)
                due_day = 29 if is_leap else 28
            elif due_day == 30:
                if due_month in [2]:
                    due_day = 28
        
        due_date = datetime(due_year, due_month, due_day).date()
        payment_date = get_payment_date(due_date)
        
        # Step 1: Apply extra payments before this payment date
        extra_before = Decimal(0)
        for extra_date in sorted(extras_by_date.keys()):
            if previous_payment_date < extra_date < payment_date:
                extra_amount = min(extras_by_date[extra_date], balance)
                extra_before += extra_amount
                balance -= extra_amount
        
        if balance <= 0:
            balance = Decimal(0)
            result.append({
                "date": payment_date.strftime("%Y-%m-%d"),
                "extra": int(extra_before),
                "interest": 0,
                "principal": 0,
                "balance": 0
            })
            break
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(previous_payment_date, due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(interest_days) / Decimal(360)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        # Step 3: Apply extra payments on this payment date
        extra_on_date = Decimal(0)
        if payment_date in extras_by_date:
            extra_amount = min(extras_by_date[payment_date], balance)
            extra_on_date += extra_amount
            balance -= extra_amount
        
        # Step 4: Apply principal
        if payment_num == count:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        
        balance -= principal_part
        balance = max(balance, Decimal(0))
        
        result.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(extra_before + extra_on_date),
            "interest": int(interest),
            "principal": int(principal_part),
            "balance": int(balance)
        })
        
        previous_payment_date = payment_date
        
        if balance == 0:
            break
    
    return result
