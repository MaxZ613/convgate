def solve(data):
    import calendar
    from datetime import date, timedelta
    
    def parse_date(s):
        if s is None:
            return None
        parts = s.split('-')
        if len(parts) == 2:
            y, m = int(parts[0]), int(parts[1])
            last_day = calendar.monthrange(y, m)[1]
            return date(y, m, last_day)
        else:
            return date(int(parts[0]), int(parts[1]), int(parts[2]))
    
    batches = data['batches']
    orders = data['orders']
    count_on = parse_date(data['count_on'])
    warn_days = data['warn_days']
    
    # Parse batch info
    batch_info = {}
    for b in batches:
        bid = b['id']
        expires = parse_date(b['expires']) if b['expires'] else None
        received = parse_date(b['received'])
        held_from = parse_date(b['held_from']) if b['held_from'] else None
        held_until = parse_date(b['held_until']) if b['held_until'] else None
        batch_info[bid] = {
            'id': bid,
            'product': b['product'],
            'received': received,
            'units': b['units'],
            'expires': expires,
            'held_from': held_from,
            'held_until': held_until,
            'original_index': batches.index(b)
        }
    
    # Units remaining (mutable)
    units_left = {b['id']: b['units'] for b in batches}
    
    # Sort orders: by date, then original order
    indexed_orders = [(i, o) for i, o in enumerate(orders)]
    indexed_orders_sorted = sorted(indexed_orders, key=lambda x: (parse_date(x[1]['date']), x[0]))
    
    order_results = [None] * len(orders)
    
    for orig_idx, order in indexed_orders_sorted:
        order_date = parse_date(order['date'])
        
        # Orders on or after count_on are not handled
        if order_date >= count_on:
            order_results[orig_idx] = None
            continue
        
        product = order['product']
        needed = order['units']
        min_days = order['min_days']
        
        # Find eligible batches
        eligible = []
        for b in batches:
            bid = b['id']
            bi = batch_info[bid]
            if bi['product'] != product:
                continue
            if bi['received'] >= order_date:  # must arrive before order date
                continue
            if units_left[bid] <= 0:
                continue
            # Check hold
            hf, hu = bi['held_from'], bi['held_until']
            if hf is not None:
                if hu is None:
                    if order_date >= hf:
                        continue
                else:
                    if hf <= order_date < hu:
                        continue
            # Check expiry with min_days
            exp = bi['expires']
            if exp is not None:
                last_day = exp
                if (last_day - order_date).days < min_days:
                    continue
            eligible.append(bid)
        
        # Sort eligible batches
        def batch_key(bid):
            bi = batch_info[bid]
            exp = bi['expires']
            if exp is None:
                return (1, 0, units_left[bid], bi['original_index'])
            else:
                return (0, (exp - date(2000,1,1)).days, units_left[bid], bi['original_index'])
        
        eligible.sort(key=batch_key)
        
        total_available = sum(units_left[bid] for bid in eligible)
        if total_available < needed:
            order_results[orig_idx] = []
            continue
        
        # Try single batch
        single = None
        for bid in eligible:
            if units_left[bid] >= needed:
                single = bid
                break
        
        taken = []
        if single is not None:
            units_left[single] -= needed
            taken.append({'id': single, 'units': needed})
        else:
            rem = needed
            for bid in eligible:
                if rem <= 0:
                    break
                take = min(units_left[bid], rem)
                units_left[bid] -= take
                taken.append({'id': bid, 'units': take})
                rem -= take
        
        order_results[orig_idx] = taken
    
    # Stock count
    warn_end = count_on + timedelta(days=warn_days - 1) if warn_days > 0 else count_on - timedelta(days=1)
    
    products = sorted(set(b['product'] for b in batches))
    stock = []
    for product in products:
        on_hand = 0
        expiring = 0
        expired = 0
        for b in batches:
            bid = b['id']
            bi = batch_info[bid]
            if bi['product'] != product:
                continue
            if bi['received'] >= count_on:
                continue
            ul = units_left[bid]
            if ul == 0:
                continue
            exp = bi['expires']
            if exp is not None and exp < count_on:
                expired += ul
            else:
                on_hand += ul
                if exp is not None and count_on <= exp <= warn_end:
                    expiring += ul
        stock.append({'product': product, 'on_hand': on_hand, 'expiring': expiring, 'expired': expired})
    
    return {'orders': order_results, 'stock': stock}
