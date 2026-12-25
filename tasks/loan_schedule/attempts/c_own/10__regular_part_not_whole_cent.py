from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_EVEN
from typing import Any
import json

def solve(data: dict) -> list[dict]:
    principal = Decimal(data["principal"])
    rate = Decimal(data["rate"])
    start_date = datetime.strptime(data["start"], "%Y-%m-%d").date()
    first_due = datetime.strptime(data["first_due"], "%Y-%m-%d").date()
    every = data["every"]
    count = data["count"]
    holidays = set(datetime.strptime(h, "%Y-%m-%d").date() for h in data["holidays"])
    extras = sorted(
        [(datetime.strptime(e["date"], "%Y-%m-%d").date(), Decimal(e["amount"])) 
         for e in data["extras"]], 
        key=lambda x: x[0]
    )
    
    regular_principal = (principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    def is_working_day(d):
        return d.weekday() < 5 and d not in holidays
    
    def get_payment_date(due_date):
        if is_working_day(due_date):
            return due_date
        
        # Try next working day
        next_day = due_date + timedelta(days=1)
        while not is_working_day(next_day):
            next_day += timedelta(days=1)
        
        # If next working day is in different month, use last working day before due date
        if next_day.month != due_date.month or next_day.year != due_date.year:
            prev_day = due_date - timedelta(days=1)
            while not is_working_day(prev_day):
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
        
        # Check if d2 is 31 and d1 is 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
    
    schedule = []
    balance = principal
    prev_payment_date = start_date
    extra_idx = 0
    
    for payment_num in range(1, count + 1):
        months = first_due.month - 1 + (payment_num - 1) * every
        year, month = first_due.year + months // 12, months % 12 + 1
        last = (datetime(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)).day
        due_date = datetime(year, month, min(first_due.day, last)).date()
        payment_date = get_payment_date(due_date)
        
        # Step 1: Apply extra payments before this payment date
        extra_before = Decimal(0)
        while extra_idx < len(extras) and extras[extra_idx][0] < payment_date:
            amount = min(extras[extra_idx][1], balance)
            balance -= amount
            extra_before += amount
            extra_idx += 1
        
        if balance <= 0:
            balance = Decimal(0)
            schedule.append({
                "date": payment_date.strftime("%Y-%m-%d"),
                "extra": int(extra_before),
                "interest": 0,
                "principal": 0,
                "balance": 0
            })
            break
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(prev_payment_date, due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(interest_days) / Decimal(360)).quantize(
            Decimal("1"), rounding=ROUND_HALF_EVEN
        )
        
        # Step 3: Apply extra payments on this payment date
        extra_on_date = Decimal(0)
        while extra_idx < len(extras) and extras[extra_idx][0] == payment_date:
            amount = min(extras[extra_idx][1], balance)
            balance -= amount
            extra_on_date += amount
            extra_idx += 1
        
        extra_total = extra_before + extra_on_date
        
        # Step 4: Apply principal
        if payment_num == count:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        
        balance -= principal_part
        balance = max(balance, Decimal(0))
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(extra_total),
            "interest": int(interest),
            "principal": int(principal_part),
            "balance": int(balance)
        })
        
        prev_payment_date = due_date
        
        if balance <= 0:
            break
    
    return schedule
