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
    
    # Initialize batch state
    batch_state = {}
    for batch in batches:
        batch_state[batch["id"]] = {
            "product": batch["product"],
            "received": parse_date(batch["received"]),
            "units": batch["units"],
            "expires": parse_date(batch["expires"]) if batch["expires"] else None,
            "held_from": parse_date(batch["held_from"]) if batch["held_from"] else None,
            "held_until": parse_date(batch["held_until"]) if batch["held_until"] else None,
            "original_index": batches.index(batch)
        }
    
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
        
        # Find available batches for this order
        available = []
        for batch_id, state in batch_state.items():
            if state["product"] != product:
                continue
            if state["received"] >= order_date:  # Must be received before order date
                continue
            if state["held_from"] and state["held_from"] <= order_date:
                if state["held_until"] is None or state["held_until"] > order_date:
                    continue  # Batch is on hold
            if state["units"] <= 0:
                continue
            
            # Check min_days requirement
            if state["expires"]:
                days_left = (state["expires"] - order_date).days
                if days_left < min_days:
                    continue
            
            last_day = state["expires"] if state["expires"] else None
            available.append((batch_id, last_day))
        
        # Sort available batches
        def sort_key(item):
            batch_id, last_day = item
            if last_day is None:
                return (1, 0, batch_state[batch_id]["original_index"])  # Non-expiring at end
            else:
                return (0, last_day, batch_state[batch_id]["units"], batch_state[batch_id]["original_index"])
        
        available.sort(key=sort_key)
        
        # Try to fulfill order
        taken = []
        remaining = units_needed
        
        # First check if single batch has enough
        single_batch = None
        for batch_id, _ in available:
            if batch_state[batch_id]["units"] >= remaining:
                single_batch = batch_id
                break
        
        if single_batch:
            taken.append({"id": single_batch, "units": remaining})
            batch_state[single_batch]["units"] -= remaining
            remaining = 0
        else:
            # Take from multiple batches in sequence
            for batch_id, _ in available:
                if remaining <= 0:
                    break
                available_units = batch_state[batch_id]["units"]
                take = min(remaining, available_units)
                taken.append({"id": batch_id, "units": take})
                batch_state[batch_id]["units"] -= take
                remaining -= take
        
        if remaining > 0:
            # Order turned down
            order_results.append([])
            # Restore units
            for item in taken:
                batch_state[item["id"]]["units"] += item["units"]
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
    
    for batch_id, state in batch_state.items():
        product = state["product"]
        units = state["units"]
        
        if units <= 0:
            continue
        
        received = state["received"]
        if received >= count_date:
            continue  # Not received before count
        
        if state["expires"] and state["expires"] < count_date:
            stock_dict[product]["expired"] += units
        else:
            stock_dict[product]["on_hand"] += units
            
            if state["expires"]:
                days_until_expiry = (state["expires"] - count_date).days
                if 0 <= days_until_expiry < warn_days:
                    stock_dict[product]["expiring"] += units
    
    stock_list = [{"product": p, "on_hand": stock_dict[p]["on_hand"], 
                   "expiring": stock_dict[p]["expiring"], "expired": stock_dict[p]["expired"]}
                  for p in sorted(stock_dict.keys())]
    
    return {"orders": order_results, "stock": stock_list}
