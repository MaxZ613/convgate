import json
from datetime import datetime, timedelta
from calendar import monthrange

def solve(data):
    batches = data['batches']
    orders = data['orders']
    count_on = data['count_on']
    warn_days = data['warn_days']
    
    # Parse dates
    def parse_date(date_str):
        if date_str is None:
            return None
        if len(date_str) == 7:  # YYYY-MM
            year, month = int(date_str[:4]), int(date_str[5:7])
            day = monthrange(year, month)[1]
            return datetime(year, month, day)
        return datetime.strptime(date_str, "%Y-%m-%d")
    
    count_date = parse_date(count_on)
    
    # Process batches
    batch_info = {}
    for idx, batch in enumerate(batches):
        batch_info[batch['id']] = {
            'product': batch['product'],
            'received': parse_date(batch['received']),
            'units': batch['units'],
            'expires': parse_date(batch['expires']) if batch['expires'] else None,
            'held_from': parse_date(batch['held_from']) if batch['held_from'] else None,
            'held_until': parse_date(batch['held_until']) if batch['held_until'] else None,
            'used': 0,
            'index': idx
        }
    
    # Process orders
    order_results = []
    for order in sorted(orders, key=lambda o: o["date"]):
        order_date = parse_date(order['date'])
        
        # Skip if order date is on or after count date
        if order_date >= count_date:
            order_results.append(None)
            continue
        
        product = order['product']
        units_needed = order['units']
        min_days = order['min_days']
        
        # Find usable batches
        usable = []
        for batch_id, info in batch_info.items():
            if info['product'] != product:
                continue
            if info['received'] >= order_date:
                continue
            if info['units'] - info['used'] <= 0:
                continue
            # Check hold
            if info['held_from'] and info['held_until'] is None:
                # Still on hold
                if info['held_from'] <= order_date:
                    continue
            elif info['held_from'] and info['held_from'] <= order_date and order_date <= info['held_until']:
                # On hold during order date
                continue
            # Check min_days
            if info['expires'] is None:
                # Doesn't expire, meets any min_days
                pass
            elif (info['expires'] - order_date).days >= min_days:
                pass
            else:
                continue
            
            usable.append((batch_id, info))
        
        # Sort usable batches
        def sort_key(item):
            batch_id, info = item
            if info['expires'] is None:
                return (1, 0, info['units'] - info['used'], info['index'])  # Non-expiring last
            return (0, info['expires'].toordinal(), info['units'] - info['used'], info['index'])
        
        usable.sort(key=sort_key)
        
        # Try to fulfill order
        taken = []
        remaining = units_needed
        
        # First check if single batch has enough
        single_batch = None
        for batch_id, info in usable:
            available = info['units'] - info['used']
            if available >= remaining:
                single_batch = (batch_id, info)
                break
        
        if single_batch:
            batch_id, info = single_batch
            taken.append({'id': batch_id, 'units': remaining})
            info['used'] += remaining
        else:
            # Try to take from multiple batches
            for batch_id, info in usable:
                available = info['units'] - info['used']
                take = min(available, remaining)
                taken.append({'id': batch_id, 'units': take})
                info['used'] += take
                remaining -= take
                if remaining == 0:
                    break
            
            if remaining > 0:
                # Order turned down
                # Reverse the usage
                for item in taken:
                    batch_info[item['id']]['used'] -= item['units']
                order_results.append([])
                continue
        
        order_results.append(taken)
    
    places = sorted(range(len(orders)), key=lambda i: orders[i]["date"])
    order_results = [r for _, r in sorted(zip(places, order_results), key=lambda pair: pair[0])]

    # Stock count
    stock_dict = {}
    for batch_id, info in batch_info.items():
        product = info['product']
        if product not in stock_dict:
            stock_dict[product] = {'on_hand': 0, 'expiring': 0, 'expired': 0}
        
        remaining = info['units'] - info['used']
        if remaining <= 0:
            continue
        
        # Only count batches received before count_date
        if info['received'] >= count_date:
            continue
        
        if info['expires'] and info['expires'] < count_date:
            stock_dict[product]['expired'] += remaining
        else:
            stock_dict[product]['on_hand'] += remaining
            # Check if expiring
            if info['expires']:
                days_until_expiry = (info['expires'] - count_date).days
                if 0 <= days_until_expiry < warn_days:
                    stock_dict[product]['expiring'] += remaining
    
    stock_result = []
    for product in sorted(stock_dict.keys()):
        stock_result.append({
            'product': product,
            'on_hand': stock_dict[product]['on_hand'],
            'expiring': stock_dict[product]['expiring'],
            'expired': stock_dict[product]['expired']
        })
    
    return {
        'orders': order_results,
        'stock': stock_result
    }
