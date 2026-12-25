import json
from datetime import datetime, timedelta
from calendar import monthrange

def solve(data):
    batches = data["batches"]
    orders = data["orders"]
    count_on = data["count_on"]
    warn_days = data["warn_days"]
    
    count_date = datetime.strptime(count_on, "%Y-%m-%d").date()
    
    # Parse expiry dates
    def parse_expiry(expiry_str):
        if expiry_str is None:
            return None
        if len(expiry_str) == 7:  # YYYY-MM
            year, month = int(expiry_str[:4]), int(expiry_str[5:7])
            day = monthrange(year, month)[1]
            return datetime(year, month, day).date()
        else:  # YYYY-MM-DD
            return datetime.strptime(expiry_str, "%Y-%m-%d").date()
    
    def parse_date(date_str):
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    
    # Process batches
    batch_info = {}
    for batch in batches:
        batch_info[batch["id"]] = {
            "product": batch["product"],
            "received": parse_date(batch["received"]),
            "units": batch["units"],
            "expires": parse_expiry(batch["expires"]),
            "held_from": parse_date(batch["held_from"]) if batch["held_from"] else None,
            "held_until": parse_date(batch["held_until"]) if batch["held_until"] else None,
        }
    
    # Track units used from each batch
    used = {bid: 0 for bid in batch_info}
    order_results = []
    
    # Process orders
    sorted_orders = sorted(enumerate(orders), key=lambda x: (parse_date(x[1]["date"]), x[0]))
    
    for orig_idx, order in sorted_orders:
        order_date = parse_date(order["date"])
        
        # Only process orders before count_on
        if order_date >= count_date:
            order_results.append((orig_idx, None))
            continue
        
        product = order["product"]
        units_needed = order["units"]
        min_days = order["min_days"]
        
        # Find eligible batches
        eligible = []
        for bid, binfo in batch_info.items():
            if binfo["product"] != product:
                continue
            if binfo["received"] >= order_date:
                continue
            if binfo["held_from"] is not None and binfo["held_from"] <= order_date:
                if binfo["held_until"] is None or binfo["held_until"] > order_date:
                    continue
            
            remaining = binfo["units"] - used[bid]
            if remaining <= 0:
                continue
            
            last_day = binfo["expires"]
            if last_day is not None and last_day < order_date:
                continue
            
            if last_day is not None and last_day < order_date + timedelta(days=min_days):
                continue
            
            eligible.append(bid)
        
        # Sort eligible batches
        def sort_key(bid):
            binfo = batch_info[bid]
            last_day = binfo["expires"]
            if last_day is None:
                return (1, None, batch_info[bid]["units"], batches.index(next(b for b in batches if b["id"] == bid)))
            else:
                return (0, last_day, batch_info[bid]["units"], batches.index(next(b for b in batches if b["id"] == bid)))
        
        eligible.sort(key=sort_key)
        
        # Try to fulfill order
        taken = []
        remaining_units = units_needed
        
        # First, try to find a single batch
        single_batch = None
        for bid in eligible:
            available = batch_info[bid]["units"] - used[bid]
            if available >= remaining_units:
                single_batch = bid
                break
        
        if single_batch is not None:
            used[single_batch] += remaining_units
            taken.append({"id": single_batch, "units": remaining_units})
        else:
            # Take from multiple batches in sequence
            for bid in eligible:
                available = batch_info[bid]["units"] - used[bid]
                if available == 0:
                    continue
                take = min(available, remaining_units)
                used[bid] += take
                taken.append({"id": bid, "units": take})
                remaining_units -= take
                if remaining_units == 0:
                    break
            
            if remaining_units > 0:
                # Order turned down
                for item in taken:
                    used[item["id"]] -= item["units"]
                taken = []
        
        order_results.append((orig_idx, taken))
    
    # Sort by original index
    order_results.sort(key=lambda x: x[0])
    final_orders = [item[1] for item in order_results]
    
    # Stock count
    stock_dict = {}
    for bid, binfo in batch_info.items():
        product = binfo["product"]
        if product not in stock_dict:
            stock_dict[product] = {"on_hand": 0, "expiring": 0, "expired": 0}
        
        remaining = binfo["units"] - used[bid]
        if remaining <= 0 or binfo["received"] >= count_date:
            continue
        
        last_day = binfo["expires"]
        if last_day is not None and last_day < count_date:
            stock_dict[product]["expired"] += remaining
        else:
            stock_dict[product]["on_hand"] += remaining
            if last_day is not None:
                days_until = (last_day - count_date).days
                if 0 <= days_until < warn_days:
                    stock_dict[product]["expiring"] += remaining
    
    stock = [{"product": p, "on_hand": stock_dict[p]["on_hand"], 
              "expiring": stock_dict[p]["expiring"], "expired": stock_dict[p]["expired"]}
             for p in sorted(stock_dict.keys())]
    
    return {"orders": final_orders, "stock": stock}
