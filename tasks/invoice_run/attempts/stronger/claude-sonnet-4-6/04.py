def solve(data):
    from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_HALF_DOWN
    
    customers = data['customers']
    tiers = data['tiers']
    tax_rates = data['tax_rates']
    minimum = data['minimum']
    invoices = data['invoices']
    
    def round_half_even(amount):
        # Round to nearest cent, half to even
        d = Decimal(amount).quantize(Decimal('1'), rounding=ROUND_HALF_EVEN)
        return int(d)
    
    def round_half_away_from_zero(amount):
        # Round to nearest cent, half away from zero
        d = Decimal(amount)
        if d >= 0:
            return int(d.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        else:
            return int(d.quantize(Decimal('1'), rounding=ROUND_HALF_DOWN))
    
    def get_tier_discount(volume):
        # volume is sum of quantities of non-credit lines for a product
        for tier in tiers:
            if tier['up_to'] is None or volume <= tier['up_to']:
                return tier['discount']
        return tiers[-1]['discount']
    
    # Build customer order and discount map
    customer_order = {c['id']: i for i, c in enumerate(customers)}
    customer_discount = {c['id']: c['discount'] for c in customers}
    
    # Sort invoices: by customer order, then by issued date (newest first), then input order
    indexed_invoices = list(enumerate(invoices))
    indexed_invoices.sort(key=lambda x: (customer_order[x[1]['customer']], x[1]['issued'], x[0]))
    # newest first means reverse date, but same day keeps input order
    # Need to sort by customer asc, issued desc, input index asc
    indexed_invoices.sort(key=lambda x: (customer_order[x[1]['customer']], [-ord(c) for c in x[1]['issued']], x[0]))
    # Better: negate date string won't work directly, use tuple negation trick
    indexed_invoices = list(enumerate(invoices))
    indexed_invoices.sort(key=lambda x: (customer_order[x[1]['customer']], x[1]['issued'], x[0]))
    # Re-sort properly
    from functools import cmp_to_key
    def cmp(a, b):
        ai, ainv = a
        bi, binv = b
        co = customer_order[ainv['customer']] - customer_order[binv['customer']]
        if co != 0: return co
        # newest first
        if ainv['issued'] > binv['issued']: return -1
        if ainv['issued'] < binv['issued']: return 1
        return ai - bi
    indexed_invoices.sort(key=cmp_to_key(cmp))
    
    results = []
    for orig_idx, inv in indexed_invoices:
        lines = inv['lines']
        cust_id = inv['customer']
        cust_disc = customer_discount[cust_id]
        
        # Compute product volumes (non-credit lines only)
        product_volume = {}
        for line in lines:
            if line['quantity'] > 0:
                p = line['product']
                product_volume[p] = product_volume.get(p, 0) + line['quantity']
        
        net_amounts = []
        tax_classes_seen = set()
        
        for line in lines:
            gross = line['quantity'] * line['unit_price']
            is_credit = line['quantity'] < 0
            
            if not is_credit:
                vol = product_volume[line['product']]
                tier_disc_rate = get_tier_discount(vol)
                vol_discount = round_half_even(Decimal(gross) * Decimal(tier_disc_rate) / Decimal(10000))
            else:
                vol_discount = 0
            
            after_vol = gross - vol_discount
            cust_discount_amt = round_half_even(Decimal(after_vol) * Decimal(cust_disc) / Decimal(10000))
            
            net = gross - vol_discount - cust_discount_amt
            net_amounts.append((net, line['tax_class']))
            tax_classes_seen.add(line['tax_class'])
        
        subtotal = sum(n for n, _ in net_amounts)
        
        # Check if invoice has only credit lines
        only_credits = all(line['quantity'] < 0 for line in lines)
        
        if not only_credits and subtotal < minimum['amount']:
            top_up = minimum['amount'] - subtotal
        else:
            top_up = 0
        
        net_total = subtotal + top_up
        
        # Tax classes for output
        output_tax_classes = set(tax_classes_seen)
        if top_up > 0:
            output_tax_classes.add(minimum['tax_class'])
        
        # Compute taxable amounts per class
        taxable = {}
        for tc in output_tax_classes:
            taxable[tc] = 0
        for net_amt, tc in net_amounts:
            taxable[tc] = taxable.get(tc, 0) + net_amt
        if top_up > 0:
            tc = minimum['tax_class']
            taxable[tc] = taxable.get(tc, 0) + top_up
        
        taxes = []
        total_tax = 0
        for tc in sorted(output_tax_classes):
            rate = tax_rates[tc]
            tax_amt = round_half_away_from_zero(Decimal(taxable[tc]) * Decimal(rate) / Decimal(10000))
            taxes.append([tc, tax_amt])
            total_tax += tax_amt
        
        total = net_total + total_tax
        
        results.append({
            'id': inv['id'],
            'top_up': top_up,
            'net': net_total,
            'taxes': taxes,
            'total': total
        })
    
    return results
