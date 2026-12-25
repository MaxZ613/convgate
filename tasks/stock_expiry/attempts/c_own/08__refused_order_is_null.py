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
        if len(date_str) == 7:  # YYYY-MM format
            year, month = map(int, date_str.split('-'))
            day = monthrange(year, month)[1]
            return datetime(year, month, day)
        else:  # YYYY-MM-DD format
            return datetime.strptime(date_str, '%Y-%m-%d')
    
    count_date = parse_date(count_on)
    
    # Process batches: add parsed dates and track remaining units
    batch_info = {}
    for batch in batches:
        batch_info[batch['id']] = {
            'product': batch['product'],
            'received': parse_date(batch['received']),
            'units': batch['units'],
            'expires': parse_date(batch['expires']) if batch['expires'] else None,
            'held_from': parse_date(batch['held_from']) if batch['held_from'] else None,
            'held_until': parse_date(batch['held_until']) if batch['held_until'] else None,
            'remaining': batch['units'],
            'original_index': batches.index(batch)
        }
    
    # Process orders
    order_results = []
    
    # Filter orders before count_on and sort by date
    valid_orders = [(i, order) for i, order in enumerate(orders) if parse_date(order['date']) < count_date]
    valid_orders.sort(key=lambda x: parse_date(x[1]['date']))
    
    # Track which orders were processed
    processed_indices = set(i for i, _ in valid_orders)
    
    for orig_idx, order in valid_orders:
        order_date = parse_date(order['date'])
        product = order['product']
        units_needed = order['units']
        min_days = order['min_days']
        
        # Find available batches
        available = []
        for batch_id, info in batch_info.items():
            if info['product'] != product:
                continue
            if info['received'] >= order_date:  # Must arrive before order
                continue
            if info['remaining'] <= 0:
                continue
            # Check if on hold
            if info['held_from'] is not None:
                if info['held_from'] <= order_date and (info['held_until'] is None or order_date < info['held_until']):
                    continue
            # Check expiry and min_days
            if info['expires'] is not None:
                if info['expires'] < order_date:
                    continue
                days_until_expiry = (info['expires'] - order_date).days
                if days_until_expiry < min_days:
                    continue
            
            available.append(batch_id)
        
        # Sort available batches
        def sort_key(bid):
            info = batch_info[bid]
            if info['expires'] is None:
                return (1, 0, info['remaining'], info['original_index'])  # Non-expiring last
            else:
                return (0, info['expires'].toordinal(), info['remaining'], info['original_index'])
        
        available.sort(key=sort_key)
        
        # Try to fulfill order
        taken = []
        remaining_need = units_needed
        
        # First, try to find a single batch with enough units
        single_batch = None
        for bid in available:
            if batch_info[bid]['remaining'] >= units_needed:
                single_batch = bid
                break
        
        if single_batch:
            batch_info[single_batch]['remaining'] -= units_needed
            taken.append({'id': single_batch, 'units': units_needed})
        else:
            # Try to take from multiple batches in sequence
            for bid in available:
                if remaining_need <= 0:
                    break
                info = batch_info[bid]
                take = min(remaining_need, info['remaining'])
                info['remaining'] -= take
                taken.append({'id': bid, 'units': take})
                remaining_need -= take
            
            if remaining_need > 0:
                # Order rejected - restore units
                for item in taken:
                    batch_info[item['id']]['remaining'] += item['units']
                taken = []
        
        order_results.append(taken if taken or remaining_need == 0 else None)
    
    # Build results for all orders in original order
    final_orders = []
    for i, order in enumerate(orders):
        if i in processed_indices:
            # Find the corresponding result
            for orig_idx, _ in valid_orders:
                if orig_idx == i:
                    idx = valid_orders.index((orig_idx, _))
                    final_orders.append(order_results[idx])
                    break
        else:
            final_orders.append(None)
    
    # Stock count
    stock_dict = {}
    expiry_start = count_date
    expiry_end = count_date + timedelta(days=warn_days - 1)
    
    for batch_id, info in batch_info.items():
        product = info['product']
        if product not in stock_dict:
            stock_dict[product] = {'on_hand': 0, 'expiring': 0, 'expired': 0}
        if info['received'] >= count_date:
            continue
        
        remaining = info['remaining']
        if remaining <= 0:
            continue
        
        if info['expires'] is None:
            stock_dict[product]['on_hand'] += remaining
        elif info['expires'] < count_date:
            stock_dict[product]['expired'] += remaining
        else:
            stock_dict[product]['on_hand'] += remaining
            if info['expires'] <= expiry_end:
                stock_dict[product]['expiring'] += remaining
    
    stock_list = []
    for product in sorted(stock_dict.keys()):
        stock_list.append({
            'product': product,
            'on_hand': stock_dict[product]['on_hand'],
            'expiring': stock_dict[product]['expiring'],
            'expired': stock_dict[product]['expired']
        })
    
    return {
        'orders': final_orders,
        'stock': stock_list
    }
