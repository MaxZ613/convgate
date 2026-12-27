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
        batch_info[b['id']] = {
            'id': b['id'],
            'product': b['product'],
            'received': parse_date(b['received']),
            'expires': parse_date(b['expires']),
            'held_from': parse_date(b['held_from']),
            'held_until': parse_date(b['held_until']),
            'units_left': b['units'],
            'index': i,
        }
    
    indexed_orders_sorted = sorted(enumerate(orders), key=lambda x: (parse_date(x[1]['date']), x[0]))
    order_results = [None] * len(orders)
    
    for orig_idx, order in indexed_orders_sorted:
        order_date = parse_date(order['date'])
        if order_date >= count_on:
            order_results[orig_idx] = None
            continue
        
        product = order['product']
        needed = order['units']
        min_days = order['min_days']
        
        eligible = []
        for b in batch_info.values():
            if b['product'] != product:
                continue
            if b['received'] >= order_date:
                continue
            if b['units_left'] <= 0:
                continue
            hf, hu = b['held_from'], b['held_until']
            if hf is not None:
                if hu is None:
                    if order_date >= hf:
                        continue
                else:
                    if hf <= order_date < hu:
                        continue
            exp = b['expires']
            if exp is not None:
                if exp < order_date + timedelta(days=min_days):
                    continue
            eligible.append(b)
        
        def sort_key(b):
            exp = b['expires']
            if exp is None:
                return (1, 0, b['units_left'], b['index'])
            return (0, exp.toordinal(), b['units_left'], b['index'])
        
        eligible.sort(key=sort_key)
        
        total_available = sum(b['units_left'] for b in eligible)
        if total_available < needed:
            order_results[orig_idx] = []
            continue
        
        single = next((b for b in eligible if b['units_left'] >= needed), None)
        
        result = []
        if single is not None:
            single['units_left'] -= needed
            result.append({'id': single['id'], 'units': needed})
        else:
            remaining = needed
            for b in eligible:
                if remaining <= 0:
                    break
                take = min(b['units_left'], remaining)
                b['units_left'] -= take
                remaining -= take
                result.append({'id': b['id'], 'units': take})
        
        order_results[orig_idx] = result
    
    products = sorted(set(b['product'] for b in batches))
    stock = []
    
    for product in products:
        on_hand = 0
        expiring = 0
        expired = 0
        
        for b in batch_info.values():
            if b['product'] != product:
                continue
            if b['received'] >= count_on:
                continue
            units = b['units_left']
            exp = b['expires']
            if exp is not None and exp < count_on:
                expired += units
            else:
                on_hand += units
                if exp is not None and warn_days > 0 and count_on <= exp <= count_on + timedelta(days=warn_days - 1):
                    expiring += units
        
        stock.append({'product': product, 'on_hand': on_hand, 'expiring': expiring, 'expired': expired})
    
    return {'orders': order_results, 'stock': stock}
