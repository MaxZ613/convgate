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
    
    def is_working_day(date):
        return date.weekday() < 5 and date not in holidays
    
    def get_payment_date(due_date):
        if is_working_day(due_date):
            return due_date
        
        # Try next working days in same month
        current = due_date + timedelta(days=1)
        while current.month == due_date.month:
            if is_working_day(current):
                return current
            current += timedelta(days=1)
        
        # Next working day is in another month, go back to last working day
        current = due_date - timedelta(days=1)
        while current.month == due_date.month:
            if is_working_day(current):
                return current
            current -= timedelta(days=1)
        
        return due_date
    
    def get_due_date(payment_num):
        months_ahead = (payment_num - 1) * every
        year = first_due.year + months_ahead // 12
        month = first_due.month + months_ahead % 12
        if month > 12:
            year += 1
            month -= 12
        day = first_due.day
        
        # Handle short months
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
        
        # Check if d2 is 31 and d1 is now 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
    
    regular_principal = (principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    balance = principal
    schedule = []
    previous_payment_date = start_date
    payment_num = 1
    
    while balance > 0 and payment_num <= count:
        due_date = get_due_date(payment_num)
        payment_date = get_payment_date(due_date)
        
        # Step 1: Extra payments before this payment date
        extra_used = Decimal(0)
        for extra_date in sorted(extras_by_date.keys()):
            if previous_payment_date < extra_date < payment_date:
                amount_to_use = min(extras_by_date[extra_date], balance)
                extra_used += amount_to_use
                balance -= amount_to_use
                extras_by_date[extra_date] -= amount_to_use
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(due_date if payment_num == 1 else get_due_date(payment_num - 1), due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(interest_days) / Decimal(360)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        # Step 3: Extra payments on this payment date
        if payment_date in extras_by_date:
            amount_to_use = min(extras_by_date[payment_date], balance)
            extra_used += amount_to_use
            balance -= amount_to_use
            extras_by_date[payment_date] -= amount_to_use
        
        # Step 4: Principal part
        if payment_num == count:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        
        balance -= principal_part
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(extra_used),
            "interest": int(interest),
            "principal": int(principal_part),
            "balance": int(balance)
        })
        
        previous_payment_date = payment_date
        payment_num += 1
        
        if balance <= 0:
            break
    
    return schedule
