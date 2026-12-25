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
    batch_state = {}
    for batch in batches:
        batch_state[batch["id"]] = {
            "product": batch["product"],
            "received": parse_date(batch["received"]),
            "units": batch["units"],
            "expires": parse_date(batch["expires"]) if batch["expires"] else None,
            "held_from": parse_date(batch["held_from"]) if batch["held_from"] else None,
            "held_until": parse_date(batch["held_until"]) if batch["held_until"] else None,
            "original_index": batches.index(batch),
            "units_left": batch["units"]
        }
    
    # Process orders
    order_results = []
    
    # Sort orders by date, maintaining original order for same date
    orders_with_index = [(i, order) for i, order in enumerate(orders)]
    orders_sorted = sorted(orders_with_index, key=lambda x: (parse_date(x[1]["date"]), x[0]))
    
    for orig_idx, order in orders_sorted:
        order_date = parse_date(order["date"])
        
        # Skip orders on or after count_on
        if order_date >= count_date:
            order_results.append((orig_idx, None))
            continue
        
        product = order["product"]
        units_needed = order["units"]
        min_days = order["min_days"]
        
        # Find eligible batches
        eligible = []
        for batch_id, state in batch_state.items():
            if state["product"] != product:
                continue
            if state["received"] >= order_date:  # Must arrive before order date
                continue
            if state["held_from"] and state["held_from"] <= order_date and (state["held_until"] is None or state["held_until"] > order_date):
                continue  # On hold
            if state["units_left"] <= 0:
                continue
            
            # Check min_days requirement
            if state["expires"]:
                days_until_expiry = (state["expires"] - order_date).days
                if days_until_expiry < min_days:
                    continue
            
            eligible.append((batch_id, state))
        
        # Sort eligible batches
        def sort_key(item):
            batch_id, state = item
            expires = state["expires"]
            if expires:
                return (0, expires, state["units_left"], state["original_index"])
            else:
                return (1, datetime.max, state["units_left"], state["original_index"])
        
        eligible.sort(key=sort_key)
        
        # Try to fulfill order
        taken = []
        remaining = units_needed
        
        # First check if any single batch has enough
        for batch_id, state in eligible:
            if state["units_left"] >= remaining:
                units_to_take = remaining
                taken.append({"id": batch_id, "units": units_to_take})
                state["units_left"] -= units_to_take
                remaining = 0
                break
        
        # If not, take from batches in sequence
        if remaining > 0:
            for batch_id, state in eligible:
                if remaining <= 0:
                    break
                units_to_take = min(state["units_left"], remaining)
                taken.append({"id": batch_id, "units": units_to_take})
                state["units_left"] -= units_to_take
                remaining -= units_to_take
        
        # Check if order was fulfilled
        if remaining > 0:
            # Order turned down
            order_results.append((orig_idx, []))
        else:
            order_results.append((orig_idx, taken))
    
    # Sort results back to original order
    order_results.sort(key=lambda x: x[0])
    final_orders = [result[1] for result in order_results]
    
    # Stock count
    products = {}
    for batch in batches:
        product = batch["product"]
        if product not in products:
            products[product] = {"on_hand": 0, "expiring": 0, "expired": 0}
    
    for batch_id, state in batch_state.items():
        product = state["product"]
        units = state["units_left"]
        
        if state["received"] >= count_date:
            continue  # Not received yet
        
        if state["expires"] and state["expires"] < count_date:
            products[product]["expired"] += units
        else:
            products[product]["on_hand"] += units
            if state["expires"]:
                days_to_expiry = (state["expires"] - count_date).days
                if 0 <= days_to_expiry < warn_days:
                    products[product]["expiring"] += units
    
    stock = [{"product": p, "on_hand": products[p]["on_hand"], 
              "expiring": products[p]["expiring"], "expired": products[p]["expired"]}
             for p in sorted(products.keys())]
    
    return {"orders": final_orders, "stock": stock}
