from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_EVEN
from json import dumps

def solve(data):
    principal = Decimal(data["principal"])
    rate = Decimal(data["rate"])
    start = datetime.strptime(data["start"], "%Y-%m-%d").date()
    first_due = datetime.strptime(data["first_due"], "%Y-%m-%d").date()
    every = data["every"]
    count = data["count"]
    holidays = set(datetime.strptime(d, "%Y-%m-%d").date() for d in data["holidays"])
    extras = sorted(
        [(datetime.strptime(e["date"], "%Y-%m-%d").date(), Decimal(e["amount"])) 
         for e in data["extras"]], key=lambda x: x[0]
    )
    
    def is_working_day(d):
        return d.weekday() < 5 and d not in holidays
    
    def get_payment_date(due_date):
        if is_working_day(due_date):
            return due_date
        
        # Try next working day, but check if it goes into next month
        d = due_date + timedelta(days=1)
        while not is_working_day(d):
            d += timedelta(days=1)
        
        if d.month != due_date.month or d.year != due_date.year:
            # Next working day is in another month, use last working day before due_date
            d = due_date - timedelta(days=1)
            while not is_working_day(d):
                d -= timedelta(days=1)
            return d
        
        return d
    
    def get_due_date(n):
        # Payment n (1-indexed) is due (n-1)*every months after first_due
        y, m, day = first_due.year, first_due.month, first_due.day
        months = (n - 1) * every
        m += months
        y += (m - 1) // 12
        m = (m - 1) % 12 + 1
        
        # Handle day of month
        import calendar
        last_day = calendar.monthrange(y, m)[1]
        day = min(day, last_day)
        
        return datetime(y, m, day).date()
    
    def count_interest_days(date1, date2):
        y1, m1, d1 = date1.year, date1.month, date1.day
        y2, m2, d2 = date2.year, date2.month, date2.day
        
        # Step 1: if date1 is last day of month, set d1 to 30
        import calendar
        if d1 == calendar.monthrange(y1, m1)[1]:
            d1 = 30
        
        # Step 2: if d2 is 31 and d1 is 30, set d2 to 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        
        # Step 3: calculate days
        return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)
    
    def calculate_interest(balance, days):
        interest_exact = balance * rate / Decimal(10000) * Decimal(days) / Decimal(360)
        return int(interest_exact.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))
    
    regular_principal = int((principal / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))
    
    schedule = []
    balance = principal
    prev_payment_date = start
    extra_idx = 0
    
    for payment_num in range(1, count + 1):
        due_date = get_due_date(payment_num)
        payment_date = get_payment_date(due_date)
        
        # Step 1: Apply extra payments before this payment date
        extra_used = Decimal(0)
        while extra_idx < len(extras) and extras[extra_idx][0] < payment_date:
            amount = min(extras[extra_idx][1], balance)
            balance -= amount
            extra_used += amount
            extra_idx += 1
        
        if balance <= 0:
            balance = Decimal(0)
            schedule.append({
                "date": payment_date.strftime("%Y-%m-%d"),
                "extra": int(extra_used),
                "interest": 0,
                "principal": 0,
                "balance": 0
            })
            break
        
        # Step 2: Calculate interest
        days = count_interest_days(prev_payment_date, due_date)
        interest = calculate_interest(balance, days)
        
        # Step 3: Apply extra payments on this payment date
        while extra_idx < len(extras) and extras[extra_idx][0] == payment_date:
            amount = min(extras[extra_idx][1], balance)
            balance -= amount
            extra_used += amount
            extra_idx += 1
        
        # Step 4: Apply principal
        principal_part = min(Decimal(regular_principal), balance)
        balance -= principal_part
        
        schedule.append({
            "date": payment_date.strftime("%Y-%m-%d"),
            "extra": int(extra_used),
            "interest": interest,
            "principal": int(principal_part),
            "balance": int(balance)
        })
        
        prev_payment_date = payment_date
        
        if balance <= 0:
            break
    
    return schedule
