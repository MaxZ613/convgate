import json
from datetime import datetime, timedelta

def solve(data):
    batches = data["batches"]
    orders = data["orders"]
    count_on = data["count_on"]
    warn_days = data["warn_days"]
    
    # Parse dates
    def parse_date(date_str):
        if date_str is None:
            return None
        parts = date_str.split("-")
        if len(parts) == 2:  # YYYY-MM format
            year, month = int(parts[0]), int(parts[1])
            # Last day of the month
            next_month = datetime(year + month // 12, month % 12 + 1, 1)
            return next_month - timedelta(days=1)
        else:  # YYYY-MM-DD format
            return datetime.strptime(date_str, "%Y-%m-%d")
    
    count_on_date = parse_date(count_on)
    
    # Initialize batch state
    batch_units = {}
    for batch in batches:
        batch_units[batch["id"]] = batch["units"]
    
    # Process orders
    order_results = []
    
    for order_idx, order in sorted(enumerate(orders), key=lambda pair: pair[1]["date"]):
        order_date = parse_date(order["date"])
        
        # Skip orders on count_on or later
        if order_date >= count_on_date:
            order_results.append(None)
            continue
        
        product = order["product"]
        units_needed = order["units"]
        min_days = order["min_days"]
        
        # Find eligible batches
        eligible = []
        for batch in batches:
            if batch["product"] != product:
                continue
            if batch_units[batch["id"]] == 0:
                continue
            
            received_date = parse_date(batch["received"])
            if received_date >= order_date:
                continue
            
            # Check if on hold
            held_from = parse_date(batch["held_from"]) if batch["held_from"] else None
            held_until = parse_date(batch["held_until"]) if batch["held_until"] else None
            
            if held_from is not None and held_from <= order_date:
                if held_until is None or order_date <= held_until:
                    continue
            
            # Check expiry
            expires = parse_date(batch["expires"]) if batch["expires"] else None
            if expires is not None:
                if order_date > expires:
                    continue
                days_left = (expires - order_date).days
                if days_left < min_days:
                    continue
            
            eligible.append(batch)
        
        # Sort eligible batches
        def sort_key(batch):
            expires = parse_date(batch["expires"]) if batch["expires"] else None
            if expires is None:
                return (1, 0, batch_units[batch["id"]], batches.index(batch))  # No expiry at end
            else:
                units_left = batch_units[batch["id"]]
                return (0, expires.timestamp(), units_left, batches.index(batch))
        
        eligible.sort(key=sort_key)
        
        # Try to fulfill order
        taken = []
        remaining = units_needed
        
        # First check if any single batch has enough
        single_batch = None
        for batch in eligible:
            if batch_units[batch["id"]] >= remaining:
                single_batch = batch
                break
        
        if single_batch:
            taken.append({"id": single_batch["id"], "units": remaining})
            batch_units[single_batch["id"]] -= remaining
        else:
            # Take from batches in sequence
            for batch in eligible:
                if remaining == 0:
                    break
                available = batch_units[batch["id"]]
                take = min(available, remaining)
                taken.append({"id": batch["id"], "units": take})
                batch_units[batch["id"]] -= take
                remaining -= take
            
            if remaining > 0:
                # Order turned down - restore units
                for item in taken:
                    batch_units[item["id"]] += item["units"]
                taken = []
        
        order_results.append(taken if taken else [])
    
    places = sorted(range(len(orders)), key=lambda i: orders[i]["date"])
    order_results = [r for _, r in sorted(zip(places, order_results), key=lambda pair: pair[0])]

    # Stock count
    stock_dict = {}
    for batch in batches:
        product = batch["product"]
        if product not in stock_dict:
            stock_dict[product] = {"on_hand": 0, "expiring": 0, "expired": 0}
        
        received_date = parse_date(batch["received"])
        if received_date >= count_on_date:
            continue
        
        units = batch_units[batch["id"]]
        expires = parse_date(batch["expires"]) if batch["expires"] else None
        
        if expires is not None and expires < count_on_date:
            stock_dict[product]["expired"] += units
        else:
            stock_dict[product]["on_hand"] += units
            
            if expires is not None:
                expiry_date = expires
                warning_end = count_on_date + timedelta(days=warn_days - 1)
                if count_on_date <= expiry_date <= warning_end:
                    stock_dict[product]["expiring"] += units
    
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
