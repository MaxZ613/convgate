import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_EVEN

def solve(data):
    principal = Decimal(data["principal"])
    rate = Decimal(data["rate"])
    start_date = datetime.strptime(data["start"], "%Y-%m-%d")
    first_due = datetime.strptime(data["first_due"], "%Y-%m-%d")
    every = data["every"]
    count = data["count"]
    holidays = set(datetime.strptime(d, "%Y-%m-%d") for d in data["holidays"])
    extras = sorted(
        [(datetime.strptime(e["date"], "%Y-%m-%d"), Decimal(e["amount"])) for e in data["extras"]],
        key=lambda x: x[0]
    )
    
    # Regular principal per payment
    regular_principal = (principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    # Calculate due dates
    def add_months(date, months):
        month = date.month + months
        year = date.year
        while month > 12:
            month -= 12
            year += 1
        # Handle day overflow (e.g., Jan 31 + 1 month)
        day = date.day
        while True:
            try:
                return date.replace(year=year, month=month, day=day)
            except ValueError:
                day -= 1
    
    def is_working_day(date):
        return date.weekday() < 5 and date not in holidays
    
    def get_payment_date(due_date):
        if is_working_day(due_date):
            return due_date
        
        # Try next working day
        next_day = due_date + timedelta(days=1)
        while not is_working_day(next_day):
            next_day += timedelta(days=1)
        
        # If next working day is in different month, use last working day before due_date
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
        if next_day.month != date1.month or next_day.year != date1.year:
            d1 = 30
        
        # Adjust d2 if needed
        if d2 == 31 and d1 == 30:
            d2 = 30
        
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
    
    def calculate_interest(balance, days):
        interest_exact = balance * rate / Decimal(10000) * Decimal(days) / Decimal(360)
        return interest_exact.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    schedule = []
    balance = principal
    prev_payment_date = start_date
    extra_idx = 0
    
    for payment_num in range(1, count + 1):
        due_date = add_months(first_due, (payment_num - 1) * every)
        payment_date = get_payment_date(due_date)
        
        # Step 1: Extra payments before this payment date
        total_extra = Decimal(0)
        while extra_idx < len(extras) and extras[extra_idx][0] < payment_date:
            extra_amount = extras[extra_idx][1]
            used = min(extra_amount, balance)
            balance -= used
            total_extra += used
            extra_idx += 1
        
        # Step 2: Calculate interest
        days = count_interest_days(first_due if payment_num == 1 else add_months(first_due, (payment_num - 2) * every), due_date)
        interest = calculate_interest(balance, days)
        balance -= interest
        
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
        
        if balance == 0:
            break
    
    return schedule
