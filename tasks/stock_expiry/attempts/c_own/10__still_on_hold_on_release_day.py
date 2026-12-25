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
            year, month = map(int, date_str.split('-'))
            day = monthrange(year, month)[1]
            return datetime(year, month, day)
        else:  # YYYY-MM-DD
            return datetime.fromisoformat(date_str)
    
    count_date = parse_date(count_on)
    
    # Process batches
    batch_info = {}
    for batch in batches:
        batch_id = batch["id"]
        batch_info[batch_id] = {
            "product": batch["product"],
            "received": parse_date(batch["received"]),
            "units": batch["units"],
            "expires": parse_date(batch["expires"]) if batch["expires"] else None,
            "held_from": parse_date(batch["held_from"]) if batch["held_from"] else None,
            "held_until": parse_date(batch["held_until"]) if batch["held_until"] else None,
            "original_index": batches.index(batch)
        }
    
    # Track units used from each batch
    units_used = {batch_id: 0 for batch_id in batch_info}
    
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
        for batch_id, info in batch_info.items():
            if info["product"] != product:
                continue
            if info["received"] >= order_date:  # Must arrive before order date
                continue
            if units_used[batch_id] >= info["units"]:  # No units left
                continue
            
            # Check hold status
            if info["held_from"] is not None and info["held_from"] <= order_date:
                if info["held_until"] is None:
                    continue  # Still on hold
                if order_date <= info["held_until"]:
                    continue  # Still on hold on order date
            
            # Check expiry
            last_day = info["expires"]
            if last_day is not None:
                if order_date > last_day:
                    continue
                if min_days > 0:
                    min_valid_date = order_date + timedelta(days=min_days)
                    if last_day < min_valid_date:
                        continue
            
            eligible.append(batch_id)
        
        # Sort eligible batches
        def sort_key(batch_id):
            info = batch_info[batch_id]
            last_day = info["expires"]
            if last_day is None:
                return (1, 0, info["units"] - units_used[batch_id], info["original_index"])  # Non-expiring at end
            else:
                remaining = info["units"] - units_used[batch_id]
                return (0, last_day, remaining, info["original_index"])
        
        eligible.sort(key=sort_key)
        
        # Try to fulfill order
        order_sources = []
        remaining = units_needed
        
        # First, check if any single batch has enough
        single_batch = None
        for batch_id in eligible:
            available = batch_info[batch_id]["units"] - units_used[batch_id]
            if available >= remaining:
                single_batch = batch_id
                break
        
        if single_batch is not None:
            units_taken = remaining
            units_used[single_batch] += units_taken
            order_sources.append({"id": single_batch, "units": units_taken})
        else:
            # Use batches in sequence
            for batch_id in eligible:
                if remaining == 0:
                    break
                available = batch_info[batch_id]["units"] - units_used[batch_id]
                units_taken = min(remaining, available)
                units_used[batch_id] += units_taken
                remaining -= units_taken
                order_sources.append({"id": batch_id, "units": units_taken})
            
            if remaining > 0:
                # Order rejected
                # Rollback
                for source in order_sources:
                    units_used[source["id"]] -= source["units"]
                order_results.append([])
                continue
        
        order_results.append(order_sources)
    
    places = sorted(range(len(orders)), key=lambda i: orders[i]["date"])
    order_results = [r for _, r in sorted(zip(places, order_results), key=lambda pair: pair[0])]

    # Stock count
    products = set()
    for batch_id, info in batch_info.items():
        products.add(info["product"])
    
    stock_data = {}
    for product in sorted(products):
        on_hand = 0
        expiring = 0
        expired = 0
        
        for batch_id, info in batch_info.items():
            if info["product"] != product:
                continue
            if info["received"] >= count_date:
                continue
            
            remaining = info["units"] - units_used[batch_id]
            if remaining <= 0:
                continue
            
            last_day = info["expires"]
            if last_day is not None and last_day < count_date:
                expired += remaining
            else:
                on_hand += remaining
                if last_day is not None:
                    warn_until = count_date + timedelta(days=warn_days - 1)
                    if last_day <= warn_until:
                        expiring += remaining
        
        stock_data[product] = {
            "product": product,
            "on_hand": on_hand,
            "expiring": expiring,
            "expired": expired
        }
    
    stock = [stock_data[p] for p in sorted(stock_data.keys())]
    
    return {
        "orders": order_results,
        "stock": stock
    }
