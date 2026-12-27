def solve(data):
    from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_HALF_DOWN
    
    customers = {c['id']: c for c in data['customers']}
    customer_order = [c['id'] for c in data['customers']]
    tiers = data['tiers']
    tax_rates = data['tax_rates']
    minimum = data['minimum']
    invoices = data['invoices']
    
    def get_tier_discount(volume):
        for tier in tiers:
            if tier['up_to'] is None or volume <= tier['up_to']:
                return tier['discount']
        return tiers[-1]['discount']
    
    def round_half_even(val_num, val_den=1):
        d = Decimal(val_num) / Decimal(val_den)
        return int(d.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))
    
    def round_half_away(val_num, val_den=1):
        d = Decimal(val_num) / Decimal(val_den)
        if d >= 0:
            return int(d.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        else:
            return int(d.quantize(Decimal('1'), rounding=ROUND_HALF_DOWN))
    
    cust_pos = {cid: i for i, cid in enumerate(customer_order)}
    indexed_invoices = list(enumerate(invoices))
    
    results = []
    
    for idx, inv in indexed_invoices:
        cust_id = inv['customer']
        cust_discount = customers[cust_id]['discount']
        lines = inv['lines']
        
        product_volume = {}
        for line in lines:
            if line['quantity'] > 0:
                p = line['product']
                product_volume[p] = product_volume.get(p, 0) + line['quantity']
        
        tax_classes_seen = set()
        net_per_tax = {}
        
        for line in lines:
            q = line['quantity']
            up = line['unit_price']
            tc = line['tax_class']
            tax_classes_seen.add(tc)
            gross = q * up
            
            if q < 0:
                vol_disc = 0
            else:
                volume = product_volume.get(line['product'], 0)
                tier_disc = get_tier_discount(volume)
                vol_disc = round_half_even(gross * tier_disc, 10000)
            
            after_vol = gross - vol_disc
            cust_disc = round_half_even(after_vol * cust_discount, 10000)
            
            net = gross - vol_disc - cust_disc
            net_per_tax[tc] = net_per_tax.get(tc, 0) + net
        
        subtotal = sum(net_per_tax.values())
        
        all_credit = all(line['quantity'] < 0 for line in lines)
        
        top_up = 0
        if not all_credit and subtotal < minimum['amount']:
            top_up = minimum['amount'] - subtotal
        
        min_tc = minimum['tax_class']
        if top_up > 0:
            tax_classes_seen.add(min_tc)
            net_per_tax[min_tc] = net_per_tax.get(min_tc, 0) + top_up
        
        net_total = subtotal + top_up
        
        taxes = []
        for tc in sorted(tax_classes_seen):
            taxable = net_per_tax.get(tc, 0)
            rate = tax_rates[tc]
            tax = round_half_away(taxable * rate, 10000)
            taxes.append([tc, tax])
        
        total = net_total + sum(t[1] for t in taxes)
        
        results.append((cust_pos[cust_id], inv['issued'], idx, {
            'id': inv['id'],
            'top_up': top_up,
            'net': net_total,
            'taxes': taxes,
            'total': total
        }))
    
    results.sort(key=lambda r: (r[0], r[1], r[2]))
    # newest first: reverse date within same customer
    results.sort(key=lambda r: (r[0], tuple(-ord(c) for c in r[1]), r[2]))
    
    return [r[3] for r in results]
