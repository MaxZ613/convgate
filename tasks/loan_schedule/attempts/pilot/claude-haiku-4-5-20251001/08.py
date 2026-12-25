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
    
    def is_working_day(d):
        return d.weekday() < 5 and d not in holidays
    
    def next_working_day(d):
        while not is_working_day(d):
            d += timedelta(days=1)
        return d
    
    def prev_working_day(d):
        while not is_working_day(d):
            d -= timedelta(days=1)
        return d
    
    def payment_date(due_date):
        if is_working_day(due_date):
            return due_date
        next_wd = next_working_day(due_date)
        if next_wd.month != due_date.month:
            return prev_working_day(due_date)
        return next_wd
    
    def add_months(d, m):
        month = d.month + m
        year = d.year
        while month > 12:
            month -= 12
            year += 1
        day = d.day
        while True:
            try:
                return datetime(year, month, day).date()
            except ValueError:
                day -= 1
    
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
    
    schedule = []
    balance = principal
    regular_principal = (principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    prev_payment_date = start
    extra_idx = 0
    
    for payment_num in range(1, count + 1):
        due_date = add_months(first_due, (payment_num - 1) * every)
        pmt_date = payment_date(due_date)
        
        # Step 1: Apply extra payments before this payment date
        total_extra = Decimal(0)
        while extra_idx < len(extras) and extras[extra_idx][0] < pmt_date:
            amount = min(extras[extra_idx][1], balance)
            total_extra += amount
            balance -= amount
            extra_idx += 1
        
        if balance <= 0:
            break
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(prev_payment_date, due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(interest_days) / Decimal(360)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_EVEN
        )
        balance += interest
        
        # Step 3: Apply extra payments on this payment date
        while extra_idx < len(extras) and extras[extra_idx][0] == pmt_date:
            amount = min(extras[extra_idx][1], balance)
            total_extra += amount
            balance -= amount
            extra_idx += 1
        
        if balance <= 0:
            schedule.append({
                "date": pmt_date.strftime("%Y-%m-%d"),
                "extra": int(total_extra),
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
            "date": pmt_date.strftime("%Y-%m-%d"),
            "extra": int(total_extra),
            "interest": int(interest),
            "principal": int(principal_part),
            "balance": int(balance)
        })
        
        if balance <= 0:
            break
        
        prev_payment_date = due_date
    
    return schedule
