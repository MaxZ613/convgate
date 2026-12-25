import json
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

def solve(data):
    batches = data["batches"]
    orders = data["orders"]
    count_on = data["count_on"]
    warn_days = data["warn_days"]
    
    # Parse dates
    def parse_date(date_str):
        if date_str is None:
            return None
        if len(date_str) == 7:  # YYYY-MM
            year, month = map(int, date_str.split('-'))
            # Last day of the month
            next_month = datetime(year, month, 1) + relativedelta(months=1)
            return next_month - timedelta(days=1)
        else:  # YYYY-MM-DD
            return datetime.strptime(date_str, '%Y-%m-%d')
    
    count_date = parse_date(count_on)
    
    # Initialize batch state
    batch_state = {}
    for batch in batches:
        batch_state[batch["id"]] = {
            "product": batch["product"],
            "received": parse_date(batch["received"]),
            "units": batch["units"],
            "expires": parse_date(batch["expires"]),
            "held_from": parse_date(batch["held_from"]),
            "held_until": parse_date(batch["held_until"]),
            "original_index": batches.index(batch)
        }
    
    # Process orders
    order_results = [None] * len(orders)
    
    # Sort orders by date, then by original order
    orders_with_index = [(i, order) for i, order in enumerate(orders)]
    orders_with_index.sort(key=lambda x: (parse_date(x[1]["date"]), x[0]))
    
    for orig_idx, order in orders_with_index:
        order_date = parse_date(order["date"])
        
        # Skip if order is on or after count_on
        if order_date >= count_date:
            continue
        
        product = order["product"]
        units_needed = order["units"]
        min_days = order["min_days"]
        
        # Find eligible batches
        eligible = []
        for batch_id, batch in batch_state.items():
            if batch["product"] != product:
                continue
            if batch["units"] <= 0:
                continue
            if batch["received"] >= order_date:
                continue
            
            # Check hold
            held_from = batch["held_from"]
            held_until = batch["held_until"]
            if held_from is not None and held_from <= order_date:
                if held_until is None or held_until > order_date:
                    continue
            
            # Check expiry and min_days
            expires = batch["expires"]
            if expires is not None:
                if expires < order_date:
                    continue
                if (expires - order_date).days < min_days:
                    continue
            
            eligible.append((batch_id, batch))
        
        # Sort eligible batches
        def sort_key(item):
            batch_id, batch = item
            expires = batch["expires"]
            if expires is None:
                return (1, 0, batch["original_index"])  # Non-expiring at end
            else:
                return (0, expires, batch["units"], batch["original_index"])
        
        eligible.sort(key=sort_key)
        
        # Try to fulfill order
        taken = []
        remaining = units_needed
        
        # First, try to find a single batch with enough units
        single_batch = None
        for batch_id, batch in eligible:
            if batch["units"] >= remaining:
                single_batch = (batch_id, batch)
                break
        
        if single_batch:
            batch_id, batch = single_batch
            taken.append({"id": batch_id, "units": remaining})
            batch_state[batch_id]["units"] -= remaining
            remaining = 0
        else:
            # Take from batches in sequence
            for batch_id, batch in eligible:
                if remaining <= 0:
                    break
                take = min(batch["units"], remaining)
                taken.append({"id": batch_id, "units": take})
                batch_state[batch_id]["units"] -= take
                remaining -= take
        
        if remaining > 0:
            # Order turned down
            order_results[orig_idx] = []
            # Restore units
            for item in taken:
                batch_state[item["id"]]["units"] += item["units"]
        else:
            order_results[orig_idx] = taken
    
    # Stock count
    stock_dict = {}
    for batch_id, batch in batch_state.items():
        product = batch["product"]
        if product not in stock_dict:
            stock_dict[product] = {"on_hand": 0, "expiring": 0, "expired": 0}
        
        if batch["units"] <= 0:
            continue
        
        expires = batch["expires"]
        if expires is not None and expires < count_date:
            stock_dict[product]["expired"] += batch["units"]
        else:
            stock_dict[product]["on_hand"] += batch["units"]
            if expires is not None:
                days_until_expiry = (expires - count_date).days
                if 0 <= days_until_expiry < warn_days:
                    stock_dict[product]["expiring"] += batch["units"]
    
    # Build stock output
    stock_output = []
    for product in sorted(stock_dict.keys()):
        stock_output.append({
            "product": product,
            "on_hand": stock_dict[product]["on_hand"],
            "expiring": stock_dict[product]["expiring"],
            "expired": stock_dict[product]["expired"]
        })
    
    return {
        "orders": order_results,
        "stock": stock_output
    }
