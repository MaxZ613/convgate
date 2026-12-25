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
    holidays = {datetime.strptime(d, '%Y-%m-%d').date() for d in data['holidays']}
    extras = [(datetime.strptime(e['date'], '%Y-%m-%d').date(), Decimal(e['amount'])) for e in data['extras']]
    
    extras.sort()
    extra_idx = 0
    
    regular_principal = (principal / Decimal(count)).quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
    
    balance = principal
    schedule = []
    previous_payment_date = start
    
    for payment_num in range(1, count + 1):
        # Calculate due date
        months_offset = (payment_num - 1) * every
        due_year = first_due.year + (first_due.month + months_offset - 1) // 12
        due_month = (first_due.month + months_offset - 1) % 12 + 1
        due_day = first_due.day
        
        # Handle short months
        if due_month == 2:
            if due_year % 4 == 0 and (due_year % 100 != 0 or due_year % 400 == 0):
                max_day = 29
            else:
                max_day = 28
        elif due_month in [4, 6, 9, 11]:
            max_day = 30
        else:
            max_day = 31
        
        due_day = min(due_day, max_day)
        due_date = datetime(due_year, due_month, due_day).date()
        
        # Find payment date
        payment_date = due_date
        while payment_date.weekday() >= 5 or payment_date in holidays:
            payment_date += timedelta(days=1)
            if payment_date.month != due_date.month:
                # Next working day is in another month, use last working day before due date
                payment_date = due_date
                while payment_date.weekday() >= 5 or payment_date in holidays:
                    payment_date -= timedelta(days=1)
                break
        
        # Apply extra payments before this payment date
        extra_before = Decimal(0)
        while extra_idx < len(extras) and extras[extra_idx][0] < payment_date:
            amount = min(extras[extra_idx][1], balance)
            balance -= amount
            extra_before += amount
            extra_idx += 1
        
        if balance <= 0:
            break
        
        # Calculate interest
        if payment_num == 1:
            interest_start = start
        else:
            interest_start = schedule[-1]['date_obj']
        
        interest_days = calculate_interest_days(interest_start, due_date)
        interest = (balance * rate / Decimal(10000) * Decimal(interest_days) / Decimal(360)).quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
        
        balance += interest
        
        # Apply extra payments on this payment date
        extra_on = Decimal(0)
        while extra_idx < len(extras) and extras[extra_idx][0] == payment_date:
            amount = min(extras[extra_idx][1], balance)
            balance -= amount
            extra_on += amount
            extra_idx += 1
        
        extra_total = extra_before + extra_on
        
        # Apply principal
        if payment_num == count:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        
        balance -= principal_part
        
        schedule.append({
            'date': payment_date.strftime('%Y-%m-%d'),
            'date_obj': payment_date,
            'extra': int(extra_total),
            'interest': int(interest),
            'principal': int(principal_part),
            'balance': int(balance)
        })
        
        if balance <= 0:
            break
    
    # Remove date_obj for output
    result = []
    for item in schedule:
        result.append({
            'date': item['date'],
            'extra': item['extra'],
            'interest': item['interest'],
            'principal': item['principal'],
            'balance': item['balance']
        })
    
    return result

def calculate_interest_days(date1, date2):
    """Calculate interest days using 30/360 method"""
    y1, m1, d1 = date1.year, date1.month, date1.day
    y2, m2, d2 = date2.year, date2.month, date2.day
    
    # Step 1: If date1 is last day of month, set d1 to 30
    days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if y1 % 4 == 0 and (y1 % 100 != 0 or y1 % 400 == 0):
        days_in_month[1] = 29
    
    if d1 == days_in_month[m1 - 1]:
        d1 = 30
    
    # Step 2: If d2 is 31 and d1 is now 30, set d2 to 30
    if d2 == 31 and d1 == 30:
        d2 = 30
    
    # Step 3: Calculate days
    days = 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
    return days
