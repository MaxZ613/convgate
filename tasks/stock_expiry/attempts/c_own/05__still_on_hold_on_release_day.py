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
        if len(date_str) == 7:  # YYYY-MM
            year, month = map(int, date_str.split('-'))
            day = monthrange(year, month)[1]
            return datetime(year, month, day)
        else:  # YYYY-MM-DD
            return datetime.strptime(date_str, '%Y-%m-%d')
    
    count_date = parse_date(count_on)
    
    # Process batches
    batch_state = {}  # batch_id -> {product, received, units, expires, held_from, held_until, original_index}
    for idx, batch in enumerate(batches):
        batch_state[batch['id']] = {
            'product': batch['product'],
            'received': parse_date(batch['received']),
            'units': batch['units'],
            'expires': parse_date(batch['expires']) if batch['expires'] else None,
            'held_from': parse_date(batch['held_from']) if batch['held_from'] else None,
            'held_until': parse_date(batch['held_until']) if batch['held_until'] else None,
            'original_index': idx
        }
    
    # Process orders
    order_results = []
    
    # Sort orders by date, then by original order
    orders_with_idx = [(i, o) for i, o in enumerate(orders)]
    orders_with_idx.sort(key=lambda x: (parse_date(x[1]['date']), x[0]))
    
    for orig_idx, order in orders_with_idx:
        order_date = parse_date(order['date'])
        
        # Don't handle orders on or after count_on
        if order_date >= count_date:
            order_results.append((orig_idx, None))
            continue
        
        product = order['product']
        units_needed = order['units']
        min_days = order['min_days']
        
        # Find usable batches
        usable = []
        for batch_id, batch in batch_state.items():
            if batch['product'] != product:
                continue
            if batch['received'] >= order_date:  # Must have arrived before order
                continue
            if batch['units'] <= 0:  # No units left
                continue
            # Check if on hold
            if batch['held_from'] and batch['held_until']:
                if batch['held_from'] <= order_date <= batch['held_until']:
                    continue
            elif batch['held_from'] and batch['held_from'] <= order_date:  # On hold indefinitely
                continue
            # Check min_days requirement
            if batch['expires']:
                days_left = (batch['expires'] - order_date).days
                if days_left < min_days:
                    continue
            # This batch is usable
            usable.append((batch_id, batch))
        
        # Sort usable batches
        def sort_key(item):
            batch_id, batch = item
            if batch['expires'] is None:
                return (1, 0, batch['units'], batch['original_index'])  # Non-expiring last
            else:
                return (0, batch['expires'], batch['units'], batch['original_index'])
        
        usable.sort(key=sort_key)
        
        # Try to fulfill order
        taken = []
        remaining = units_needed
        
        # First, check if any single batch has enough
        single_batch = None
        for batch_id, batch in usable:
            if batch['units'] >= remaining:
                single_batch = (batch_id, batch)
                break
        
        if single_batch:
            batch_id, batch = single_batch
            batch_state[batch_id]['units'] -= remaining
            taken.append({'id': batch_id, 'units': remaining})
            remaining = 0
        else:
            # Take from batches in sequence
            for batch_id, batch in usable:
                if remaining == 0:
                    break
                take = min(batch['units'], remaining)
                batch_state[batch_id]['units'] -= take
                taken.append({'id': batch_id, 'units': take})
                remaining -= take
        
        if remaining > 0:
            # Order turned down
            for item in taken:
                batch_state[item['id']]['units'] += item['units']
            order_results.append((orig_idx, []))
        else:
            order_results.append((orig_idx, taken))
    
    # Sort back to original order
    order_results.sort(key=lambda x: x[0])
    final_orders = [r[1] for r in order_results]
    
    # Stock count
    products = {}
    for batch_id, batch in batch_state.items():
        product = batch['product']
        if product not in products:
            products[product] = {'on_hand': 0, 'expiring': 0, 'expired': 0}
        
        units = batch['units']
        if units <= 0 or batch['received'] >= count_date:
            continue
        
        if batch['expires'] and batch['expires'] < count_date:
            products[product]['expired'] += units
        else:
            products[product]['on_hand'] += units
            if batch['expires']:
                days_until_expiry = (batch['expires'] - count_date).days
                if 0 <= days_until_expiry < warn_days:
                    products[product]['expiring'] += units
    
    stock = [{'product': p, 'on_hand': products[p]['on_hand'], 
              'expiring': products[p]['expiring'], 'expired': products[p]['expired']}
             for p in sorted(products.keys())]
    
    return {'orders': final_orders, 'stock': stock}
