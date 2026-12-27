def solve(data):
    from datetime import date, timedelta
    import calendar
    
    def parse_date(s):
        if s is None:
            return None
        parts = s.split('-')
        if len(parts) == 2:
            # YYYY-MM format - last day of month
            y, m = int(parts[0]), int(parts[1])
            last_day = calendar.monthrange(y, m)[1]
            return date(y, m, last_day)
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    
    def parse_exact_date(s):
        if s is None:
            return None
        parts = s.split('-')
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    
    batches_input = data['batches']
    orders_input = data['orders']
    count_on = parse_exact_date(data['count_on'])
    warn_days = data['warn_days']
    
    # Build batch records
    batches = []
    batch_index = {}
    for i, b in enumerate(batches_input):
        rec = {
            'id': b['id'],
            'product': b['product'],
            'received': parse_exact_date(b['received']),
            'units': b['units'],
            'expires': parse_date(b['expires']),  # last day or None
            'held_from': parse_exact_date(b.get('held_from')),
            'held_until': parse_exact_date(b.get('held_until')),
            'original_index': i,
            'units_left': b['units'],
        }
        batches.append(rec)
        batch_index[b['id']] = rec
    
    # Process orders - sort by date, then by original order
    orders_with_idx = [(i, o) for i, o in enumerate(orders_input)]
    # Handle orders before count_on only
    # Orders are handled by date earliest first, same date in listed order
    orders_sorted = sorted(orders_with_idx, key=lambda x: (parse_exact_date(x[1]['date']), x[0]))
    
    order_results = [None] * len(orders_input)
    
    for orig_idx, order in orders_sorted:
        order_date = parse_exact_date(order['date'])
        if order_date >= count_on:
            order_results[orig_idx] = None
            continue
        
        product = order['product']
        needed = order['units']
        min_days = order['min_days']
        
        # Find eligible batches
        def batch_last_day(b):
            return b['expires']  # None means no expiry
        
        def is_eligible(b):
            if b['product'] != product:
                return False
            if b['received'] >= order_date:
                return False
            if b['units_left'] <= 0:
                return False
            # Check hold
            hf = b['held_from']
            hu = b['held_until']
            if hf is not None:
                if hu is None:
                    # On hold from hf onwards
                    if order_date >= hf:
                        return False
                else:
                    # On hold from hf until hu (hu is release day, can use on hu)
                    if hf <= order_date < hu:
                        return False
            # Check expiry / min_days
            exp = b['expires']
            if exp is not None:
                # last day is exp, must have exp >= order_date + min_days
                if exp < order_date + timedelta(days=min_days):
                    return False
            return True
        
        eligible = [b for b in batches if is_eligible(b)]
        
        # Sort eligible batches
        def sort_key(b):
            exp = b['expires']
            if exp is None:
                return (1, 0, b['units_left'], b['original_index'])
            else:
                return (0, exp.toordinal(), b['units_left'], b['original_index'])
        
        eligible.sort(key=sort_key)
        
        total_available = sum(b['units_left'] for b in eligible)
        if total_available < needed:
            order_results[orig_idx] = []
            continue
        
        # Try single batch first
        single = next((b for b in eligible if b['units_left'] >= needed), None)
        if single is not None:
            single['units_left'] -= needed
            order_results[orig_idx] = [{'id': single['id'], 'units': needed}]
        else:
            # Take from batches in sequence
            result = []
            remaining = needed
            for b in eligible:
                if remaining <= 0:
                    break
                take = min(b['units_left'], remaining)
                b['units_left'] -= take
                remaining -= take
                result.append({'id': b['id'], 'units': take})
            order_results[orig_idx] = result
    
    # Stock count
    products = sorted(set(b['product'] for b in batches))
    stock = []
    warn_end = count_on + timedelta(days=warn_days - 1) if warn_days > 0 else count_on - timedelta(days=1)
    
    for product in products:
        on_hand = 0
        expiring = 0
        expired = 0
        for b in batches:
            if b['product'] != product:
                continue
            if b['received'] >= count_on:
                continue
            ul = b['units_left']
            if ul <= 0:
                continue
            exp = b['expires']
            if exp is not None and exp < count_on:
                expired += ul
            else:
                on_hand += ul
                if exp is not None and count_on <= exp <= warn_end:
                    expiring += ul
        stock.append({'product': product, 'on_hand': on_hand, 'expiring': expiring, 'expired': expired})
    
    return {'orders': order_results, 'stock': stock}
