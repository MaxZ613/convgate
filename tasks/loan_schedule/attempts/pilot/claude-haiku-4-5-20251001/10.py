import json
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_EVEN

def solve(data):
    principal = Decimal(data['principal'])
    rate = Decimal(data['rate'])
    start_date = datetime.strptime(data['start'], '%Y-%m-%d').date()
    first_due = datetime.strptime(data['first_due'], '%Y-%m-%d').date()
    every = data['every']
    count = data['count']
    holidays = set(datetime.strptime(d, '%Y-%m-%d').date() for d in data['holidays'])
    extras = data['extras']
    
    # Sort extras by date
    extras_by_date = {}
    for extra in extras:
        date = datetime.strptime(extra['date'], '%Y-%m-%d').date()
        if date not in extras_by_date:
            extras_by_date[date] = Decimal(0)
        extras_by_date[date] += Decimal(extra['amount'])
    
    # Calculate regular principal per payment
    regular_principal = (principal / Decimal(count)).quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
    
    balance = principal
    schedule = []
    previous_payment_date = start_date
    
    def is_working_day(date):
        # Check if date is Saturday (5) or Sunday (6), or in holidays
        return date.weekday() < 5 and date not in holidays
    
    def get_payment_date(due_date):
        # If due date is working day, return it
        if is_working_day(due_date):
            return due_date
        
        # Find next working day
        next_date = due_date + timedelta(days=1)
        while not is_working_day(next_date):
            next_date += timedelta(days=1)
        
        # If next working day is in different month, use last working day before due date
        if next_date.month != due_date.month or next_date.year != due_date.year:
            last_working = due_date - timedelta(days=1)
            while not is_working_day(last_working):
                last_working -= timedelta(days=1)
            return last_working
        
        return next_date
    
    def count_interest_days(date1, date2):
        # date1 and date2 are datetime.date objects
        y1, m1, d1 = date1.year, date1.month, date1.day
        y2, m2, d2 = date2.year, date2.month, date2.day
        
        # Check if date1 is last day of month
        next_day = date1 + timedelta(days=1)
        if next_day.month != date1.month:
            d1 = 30
        
        # Adjust d2 if needed
        if d2 == 31 and d1 == 30:
            d2 = 30
        
        days = 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
        return days
    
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
    
    for payment_num in range(1, count + 1):
        # Calculate due date
        due_date = add_months(first_due, (payment_num - 1) * every)
        
        # Calculate payment date
        payment_date = get_payment_date(due_date)
        
        # Step 1: Apply extra payments dated after previous and before this payment date
        extra_before = Decimal(0)
        for date, amount in sorted(extras_by_date.items()):
            if previous_payment_date < date < payment_date:
                used = min(amount, balance)
                extra_before += used
                balance -= used
        
        if balance <= 0:
            break
        
        # Step 2: Calculate interest
        interest_days = count_interest_days(due_date if payment_num > 1 else start_date, due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(interest_days) / Decimal(360)).quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
        balance += interest
        
        # Step 3: Apply extra payments dated on this payment date
        extra_on = Decimal(0)
        if payment_date in extras_by_date:
            amount = extras_by_date[payment_date]
            used = min(amount, balance)
            extra_on += used
            balance -= used
        
        # Step 4: Apply principal
        if payment_num == count:
            principal_payment = balance
        else:
            principal_payment = min(regular_principal, balance)
        
        balance -= principal_payment
        
        total_extra = extra_before + extra_on
        
        schedule.append({
            'date': payment_date.strftime('%Y-%m-%d'),
            'extra': int(total_extra),
            'interest': int(interest),
            'principal': int(principal_payment),
            'balance': int(balance) if balance > 0 else 0
        })
        
        previous_payment_date = payment_date
        
        if balance <= 0:
            break
    
    return schedule
