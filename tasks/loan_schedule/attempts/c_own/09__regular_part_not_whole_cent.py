import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_EVEN

def solve(data):
    principal = Decimal(data['principal'])
    rate = Decimal(data['rate'])
    start = datetime.strptime(data['start'], '%Y-%m-%d').date()
    first_due = datetime.strptime(data['first_due'], '%Y-%m-%d').date()
    every = data['every']
    count = data['count']
    holidays = set(datetime.strptime(h, '%Y-%m-%d').date() for h in data['holidays'])
    extras = data['extras']
    
    # Sort extras by date
    extras_by_date = {}
    for extra in extras:
        date = datetime.strptime(extra['date'], '%Y-%m-%d').date()
        if date not in extras_by_date:
            extras_by_date[date] = Decimal(0)
        extras_by_date[date] += Decimal(extra['amount'])
    
    regular_principal = (principal / count).quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
    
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
        
        # Next working day is in another month, go back to last working day before due_date
        current = due_date - timedelta(days=1)
        while current.month == due_date.month:
            if is_working_day(current):
                return current
            current -= timedelta(days=1)
        
        # Shouldn't reach here with valid input
        return due_date
    
    def add_months(date, months):
        month = date.month + months
        year = date.year
        while month > 12:
            month -= 12
            year += 1
        
        # Handle day overflow
        day = date.day
        while True:
            try:
                return datetime(year, month, day).date()
            except ValueError:
                day -= 1
    
    def count_interest_days(date1, date2):
        y1, m1, d1 = date1.year, date1.month, date1.day
        y2, m2, d2 = date2.year, date2.month, date2.day
        
        # Check if date1 is last day of its month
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
    
    for payment_num in range(1, count + 1):
        due_date = add_months(first_due, (payment_num - 1) * every)
        payment_date = get_payment_date(due_date)
        
        # Step 1: Apply extra payments before this payment date
        extra_applied = Decimal(0)
        for extra_date in sorted(extras_by_date.keys()):
            if prev_payment_date < extra_date < payment_date:
                amount_to_apply = min(extras_by_date[extra_date], balance)
                extra_applied += amount_to_apply
                balance -= amount_to_apply
                extras_by_date[extra_date] -= amount_to_apply
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(prev_due_date if payment_num > 1 else start, due_date)
        interest = (balance * rate / Decimal(10000) * interest_days / Decimal(360)).quantize(
            Decimal('1'), rounding=ROUND_HALF_EVEN
        )
        
        # Step 3: Apply extra payments on this payment date
        if payment_date in extras_by_date:
            amount_to_apply = min(extras_by_date[payment_date], balance)
            extra_applied += amount_to_apply
            balance -= amount_to_apply
            extras_by_date[payment_date] -= amount_to_apply
        
        # Step 4: Apply principal
        if payment_num == count:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        
        balance -= principal_part
        
        schedule.append({
            'date': payment_date.strftime('%Y-%m-%d'),
            'extra': int(extra_applied),
            'interest': int(interest),
            'principal': int(principal_part),
            'balance': int(balance) if balance > 0 else 0
        })
        
        if balance <= 0:
            break
        
        prev_payment_date = payment_date
        prev_due_date = due_date
    
    return schedule
