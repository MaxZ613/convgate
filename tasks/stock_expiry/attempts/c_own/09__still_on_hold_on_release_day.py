import json
from datetime import datetime, timedelta
from calendar import monthrange

def solve(data):
    batches = data["batches"]
    orders = data["orders"]
    count_on = data["count_on"]
    warn_days = data["warn_days"]
    
    # Parse dates
    def parse_date(date_str):
        if len(date_str) == 7:  # YYYY-MM
            year, month = int(date_str[:4]), int(date_str[5:7])
            day = monthrange(year, month)[1]
            return datetime(year, month, day)
        else:  # YYYY-MM-DD
            return datetime.fromisoformat(date_str)
    
    count_date = parse_date(count_on)
    
    # Initialize batch state
    batch_units = {}
    batch_info = {}
    for batch in batches:
        batch_units[batch["id"]] = batch["units"]
        batch_info[batch["id"]] = batch
    
    # Process orders
    order_results = []
    for order in sorted(orders, key=lambda o: o["date"]):
        order_date = parse_date(order["date"])
        
        # Skip orders on or after count_on
        if order_date >= count_date:
            order_results.append(None)
            continue
        
        product = order["product"]
        units_needed = order["units"]
        min_days = order["min_days"]
        
        # Find eligible batches
        eligible = []
        for batch in batches:
            batch_id = batch["id"]
            if batch["product"] != product:
                continue
            if batch_units[batch_id] == 0:
                continue
            
            received = parse_date(batch["received"])
            if received >= order_date:
                continue
            
            # Check hold
            if batch["held_from"] is not None:
                held_from = parse_date(batch["held_from"])
                if held_until := batch["held_until"]:
                    held_until = parse_date(batch["held_until"])
                    if held_from <= order_date <= held_until:
                        continue
                else:
                    if held_from <= order_date:
                        continue
            
            # Check expiry and min_days
            if batch["expires"] is not None:
                expires = parse_date(batch["expires"])
                if expires < order_date:
                    continue
                days_left = (expires - order_date).days
                if days_left < min_days:
                    continue
                last_day = expires
            else:
                last_day = None
            
            eligible.append((batch_id, last_day, batch_units[batch_id], batches.index(batch)))
        
        # Sort eligible batches
        def sort_key(item):
            batch_id, last_day, units_left, orig_idx = item
            if last_day is None:
                return (1, 0, units_left, orig_idx)
            else:
                return (0, last_day, units_left, orig_idx)
        
        eligible.sort(key=sort_key)
        
        # Try to fulfill order
        taken = []
        remaining = units_needed
        fulfilled = True
        
        # First, check if any single batch has enough
        single_batch = None
        for batch_id, last_day, units_left, orig_idx in eligible:
            if batch_units[batch_id] >= remaining:
                single_batch = (batch_id, last_day, units_left, orig_idx)
                break
        
        if single_batch:
            batch_id = single_batch[0]
            taken.append({"id": batch_id, "units": remaining})
            batch_units[batch_id] -= remaining
            remaining = 0
        else:
            # Use batches in sequence
            for batch_id, last_day, units_left, orig_idx in eligible:
                available = batch_units[batch_id]
                take = min(available, remaining)
                if take > 0:
                    taken.append({"id": batch_id, "units": take})
                    batch_units[batch_id] -= take
                    remaining -= take
                if remaining == 0:
                    break
        
        if remaining > 0:
            # Order turned down
            for item in taken:
                batch_units[item["id"]] += item["units"]
            order_results.append([])
        else:
            order_results.append(taken)
    
    places = sorted(range(len(orders)), key=lambda i: orders[i]["date"])
    order_results = [r for _, r in sorted(zip(places, order_results), key=lambda pair: pair[0])]

    # Stock count
    stock_dict = {}
    for batch in batches:
        product = batch["product"]
        if product not in stock_dict:
            stock_dict[product] = {"on_hand": 0, "expiring": 0, "expired": 0}
        
        batch_id = batch["id"]
        units = batch_units[batch_id]
        
        if units == 0:
            continue
        
        received = parse_date(batch["received"])
        if received >= count_date:
            continue
        
        if batch["expires"] is not None:
            expires = parse_date(batch["expires"])
            if expires < count_date:
                stock_dict[product]["expired"] += units
            else:
                stock_dict[product]["on_hand"] += units
                warn_end = count_date + timedelta(days=warn_days - 1)
                if expires <= warn_end:
                    stock_dict[product]["expiring"] += units
        else:
            stock_dict[product]["on_hand"] += units
    
    stock = [{"product": p, "on_hand": stock_dict[p]["on_hand"], 
              "expiring": stock_dict[p]["expiring"], "expired": stock_dict[p]["expired"]}
             for p in sorted(stock_dict.keys())]
    
    return {"orders": order_results, "stock": stock}
