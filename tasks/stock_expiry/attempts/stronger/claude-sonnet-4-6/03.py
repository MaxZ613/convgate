def solve(data):
    from datetime import date, timedelta
    import calendar
    
    def parse_date(s):
        if s is None:
            return None
        parts = s.split('-')
        if len(parts) == 2:
            y, m = int(parts[0]), int(parts[1])
            last_day = calendar.monthrange(y, m)[1]
            return date(y, m, last_day)
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    
    batches = data['batches']
    orders = data['orders']
    count_on = parse_date(data['count_on'])
    warn_days = data['warn_days']
    
    batch_info = {}
    for i, b in enumerate(batches):
        last_day = parse_date(b['expires'])
        received = parse_date(b['received'])
        held_from = parse_date(b['held_from'])
        held_until = parse_date(b['held_until'])
        batch_info[b['id']] = {
            'idx': i,
            'product': b['product'],
            'received': received,
            'units': b['units'],
            'last_day': last_day,
            'held_from': held_from,
            'held_until': held_until,
        }
    
    units_left = {b['id']: b['units'] for b in batches}
    
    def is_on_hold(bid, order_date):
        info = batch_info[bid]
        hf = info['held_from']
        hu = info['held_until']
        if hf is None:
            return False
        if order_date >= hf:
            if hu is None or order_date < hu:
                return True
        return False
    
    def batch_sequence(bids):
        def key(bid):
            info = batch_info[bid]
            ld = info['last_day']
            idx = info['idx']
            ul = units_left[bid]
            if ld is None:
                return (1, date(9999, 12, 31), ul, idx)
            return (0, ld, ul, idx)
        return sorted(bids, key=key)
    
    indexed_orders = list(enumerate(orders))
    indexed_orders_sorted = sorted(indexed_orders, key=lambda x: (parse_date(x[1]['date']), x[0]))
    
    results_map = {}
    
    for orig_idx, order in indexed_orders_sorted:
        order_date = parse_date(order['date'])
        
        if order_date >= count_on:
            results_map[orig_idx] = None
            continue
        
        product = order['product']
        needed = order['units']
        min_days = order['min_days']
        
        eligible = []
        for bid, info in batch_info.items():
            if info['product'] != product:
                continue
            if info['received'] >= order_date:
                continue
            if units_left[bid] <= 0:
                continue
            if is_on_hold(bid, order_date):
                continue
            ld = info['last_day']
            if ld is not None:
                if (ld - order_date).days < min_days:
                    continue
            eligible.append(bid)
        
        seq = batch_sequence(eligible)
        total_available = sum(units_left[bid] for bid in seq)
        
        if total_available < needed:
            results_map[orig_idx] = []
            continue
        
        single = None
        for bid in seq:
            if units_left[bid] >= needed:
                single = bid
                break
        
        taken = []
        if single is not None:
            units_left[single] -= needed
            taken = [{'id': single, 'units': needed}]
        else:
            remaining = needed
            for bid in seq:
                if remaining <= 0:
                    break
                take = min(units_left[bid], remaining)
                units_left[bid] -= take
                taken.append({'id': bid, 'units': take})
                remaining -= take
        
        results_map[orig_idx] = taken
    
    order_results = [results_map[i] for i in range(len(orders))]
    
    products = sorted(set(b['product'] for b in batches))
    stock = []
    
    for product in products:
        on_hand = 0
        expiring = 0
        expired = 0
        
        for b in batches:
            if b['product'] != product:
                continue
            bid = b['id']
            info = batch_info[bid]
            
            if info['received'] >= count_on:
                continue
            
            ul = units_left[bid]
            ld = info['last_day']
            
            if ld is not None and ld < count_on:
                expired += ul
            else:
                on_hand += ul
                if ld is not None and warn_days > 0:
                    warn_end = count_on + timedelta(days=warn_days - 1)
                    if count_on <= ld <= warn_end:
                        expiring += ul
        
        stock.append({'product': product, 'on_hand': on_hand, 'expiring': expiring, 'expired': expired})
    
    return {'orders': order_results, 'stock': stock}
