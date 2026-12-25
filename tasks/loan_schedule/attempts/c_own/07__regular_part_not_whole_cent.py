from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_EVEN
from typing import Any

def solve(data: dict[str, Any]) -> list[dict[str, Any]]:
    principal = Decimal(data["principal"])
    rate = Decimal(data["rate"])
    start_date = datetime.strptime(data["start"], "%Y-%m-%d").date()
    first_due = datetime.strptime(data["first_due"], "%Y-%m-%d").date()
    every = data["every"]
    count = data["count"]
    holidays = set(datetime.strptime(d, "%Y-%m-%d").date() for d in data["holidays"])
    extras = data["extras"]
    
    # Sort extras by date
    extras_by_date = {}
    for extra in extras:
        date = datetime.strptime(extra["date"], "%Y-%m-%d").date()
        if date not in extras_by_date:
            extras_by_date[date] = Decimal(0)
        extras_by_date[date] += Decimal(extra["amount"])
    
    regular_principal = (principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    
    balance = principal
    schedule = []
    previous_payment_date = start_date
    
    for payment_num in range(1, count + 1):
        # Calculate due date
        due_date = add_months(first_due, (payment_num - 1) * every)
        
        # Calculate payment date
        payment_date = get_payment_date(due_date, holidays)
        
        # Step 1: Apply extra payments before this payment date
        extra_before = Decimal(0)
        for extra_date in sorted(extras_by_date.keys()):
            if previous_payment_date < extra_date < payment_date:
                amount = min(extras_by_date[extra_date], balance)
                balance -= amount
                extra_before += amount
        
        # Step 2: Calculate interest
        if balance > 0:
            days = count_interest_days(prev_due_date if payment_num > 1 else start_date, due_date)
            interest = (balance * rate / Decimal(10000) * Decimal(days) / Decimal(360)).quantize(
                Decimal("1"), rounding=ROUND_HALF_EVEN
            )
        else:
            interest = Decimal(0)
        
        # Step 3: Apply extra payments on this payment date
        extra_on = Decimal(0)
        if payment_date in extras_by_date:
            amount = min(extras_by_date[payment_date], balance)
            balance -= amount
            extra_on += amount
        
        total_extra = extra_before + extra_on
        
        # Step 4: Apply principal
        if payment_num == count:
            principal_part = balance
        else:
            principal_part = min(regular_principal, balance)
        
        balance -= principal_part
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(total_extra),
            "interest": int(interest),
            "principal": int(principal_part),
            "balance": int(balance)
        })
        
        previous_payment_date = payment_date
        prev_due_date = due_date
        
        # Stop if balance is 0
        if balance <= 0:
            break
    
    return schedule


def add_months(date, months):
    """Add months to a date, handling month-end edge cases."""
    month = date.month + months
    year = date.year
    while month > 12:
        month -= 12
        year += 1
    
    day = date.day
    # Handle month-end: if day doesn't exist in target month, use last day
    while True:
        try:
            return datetime(year, month, day).date()
        except ValueError:
            day -= 1


def is_working_day(date, holidays):
    """Check if a date is a working day (not Saturday, Sunday, or holiday)."""
    if date.weekday() >= 5:  # Saturday=5, Sunday=6
        return False
    if date in holidays:
        return False
    return True


def get_payment_date(due_date, holidays):
    """Get the payment date from the due date."""
    # If due date is a working day, return it
    if is_working_day(due_date, holidays):
        return due_date
    
    # Try next working days in same month
    next_date = due_date + timedelta(days=1)
    while next_date.month == due_date.month:
        if is_working_day(next_date, holidays):
            return next_date
        next_date += timedelta(days=1)
    
    # If no working day found in same month, use last working day before due date
    prev_date = due_date - timedelta(days=1)
    while prev_date.month == due_date.month:
        if is_working_day(prev_date, holidays):
            return prev_date
        prev_date -= timedelta(days=1)
    
    # Fallback (shouldn't happen with valid input)
    return due_date


def count_interest_days(date1, date2):
    """Count interest days between two dates using 30-day month convention."""
    y1, m1, d1 = date1.year, date1.month, date1.day
    y2, m2, d2 = date2.year, date2.month, date2.day
    
    # Step 1: If date1 is last day of month, set d1 to 30
    if is_last_day_of_month(date1):
        d1 = 30
    
    # Step 2: If d2 is 31 and d1 is now 30, set d2 to 30
    if d2 == 31 and d1 == 30:
        d2 = 30
    
    # Step 3: Calculate days
    days = 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
    return days


def is_last_day_of_month(date):
    """Check if a date is the last day of its month."""
    next_day = date + timedelta(days=1)
    return next_day.month != date.month
