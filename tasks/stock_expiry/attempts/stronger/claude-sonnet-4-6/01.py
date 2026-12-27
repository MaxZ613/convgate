def solve(data):
    import calendar
    from datetime import date, timedelta
    
    def parse_date(s):
        if s is None:
            return None
        parts = s.split('-')
        if len(parts) == 2:
            y, m = int(parts[0]), int(parts[1])
            return date(y, m, calendar.monthrange(y, m)[1])
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    
    batches = data['batches']
    orders = data['orders']
    count_on = parse_date(data['count_on'])
    warn_days = data['warn_days']
    
    batch_state = {}
    for i, b in enumerate(batches):
        batch_state[b['id']] = {
            'idx': i, 'id': b['id'], 'product': b['product'],
            'received': parse_date(b['received']), 'units': b['units'],
            'expires': parse_date(b['expires']),
            'held_from': parse_date(b['held_from']),
            'held_until': parse_date(b['held_until']),
        }
    
    indexed_orders = sorted(enumerate(orders), key=lambda x: (parse_date(x[1]['date']), x[0]))
    order_results = [None] * len(orders)
    
    for orig_idx, order in indexed_orders:
        order_date = parse_date(order['date'])
        if order_date >= count_on:
            continue
        
        product = order['product']
        min_days = order['min_days']
        needed = order['units']
        
        eligible = []
        for b in batch_state.values():
            if b['product'] != product or b['received'] >= order_date or b['units'] <= 0:
                continue
            hf, hu = b['held_from'], b['held_until']
            if hf is not None:
                if hu is None:
                    if order_date >= hf:
                        continue
                elif hf <= order_date < hu:
                    continue
            exp = b['expires']
            if exp is not None and (exp - order_date).days < min_days:
                continue
            eligible.append(b)
        
        def sort_key(b):
            return (0, b['expires'], b['units'], b['idx']) if b['expires'] else (1, date(9999,12,31), b['units'], b['idx'])
        
        eligible.sort(key=sort_key)
        
        if sum(b['units'] for b in eligible) < needed:
            order_results[orig_idx] = []
            continue
        
        single = next((b for b in eligible if b['units'] >= needed), None)
        taken = []
        if single:
            taken.append({'id': single['id'], 'units': needed})
            single['units'] -= needed
        else:
            rem = needed
            for b in eligible:
                if rem <= 0: break
                take = min(b['units'], rem)
                taken.append({'id': b['id'], 'units': take})
                b['units'] -= take
                rem -= take
        order_results[orig_idx] = taken
    
    warn_end = count_on + timedelta(days=warn_days - 1) if warn_days > 0 else None
    products = sorted(set(b['product'] for b in batches))
    stock = []
    for product in products:
        on_hand = expired = expiring = 0
        for b in batch_state.values():
            if b['product'] != product or b['received'] >= count_on or b['units'] == 0:
                continue
            exp = b['expires']
            if exp is not None and exp < count_on:
                expired += b['units']
            else:
                on_hand += b['units']
                if exp is not None and warn_days > 0 and count_on <= exp <= warn_end:
                    expiring += b['units']
        stock.append({'product': product, 'on_hand': on_hand, 'expiring': expiring, 'expired': expired})
    
    return {'orders': order_results, 'stock': stock}
