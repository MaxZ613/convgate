from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from datetime import datetime

def solve(data):
    customers = {c['id']: c['discount'] for c in data['customers']}
    tiers = data['tiers']
    tax_rates = data['tax_rates']
    minimum = data['minimum']
    invoices = data['invoices']
    
    # Calculate line amounts and group by customer
    invoice_results = []
    
    for invoice in invoices:
        customer_id = invoice['customer']
        customer_discount = customers[customer_id]
        
        # Calculate product volumes (excluding credit lines)
        volumes = {}
        for line in invoice['lines']:
            if line['quantity'] > 0:
                product = line['product']
                volumes[product] = volumes.get(product, 0) + line['quantity']
        
        # Process each line
        line_results = []
        for line in invoice['lines']:
            product = line['product']
            quantity = line['quantity']
            unit_price = line['unit_price']
            tax_class = line['tax_class']
            
            gross = quantity * unit_price
            
            # Volume discount (only for non-credit lines)
            volume_discount = Decimal(0)
            if quantity > 0:
                volume = volumes[product]
                tier_discount = 0
                for tier in tiers:
                    if tier['up_to'] is None or volume <= tier['up_to']:
                        tier_discount = tier['discount']
                        break
                volume_discount = Decimal(gross) * Decimal(tier_discount) / Decimal(10000)
                volume_discount = volume_discount.quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
            
            # Customer discount
            after_volume = Decimal(gross) - volume_discount
            customer_disc = after_volume * Decimal(customer_discount) / Decimal(10000)
            customer_disc = customer_disc.quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
            
            net_line = Decimal(gross) - volume_discount - customer_disc
            
            line_results.append({
                'net': net_line,
                'tax_class': tax_class
            })
        
        # Calculate subtotal
        subtotal = sum(lr['net'] for lr in line_results)
        
        # Determine if invoice has only credit lines
        has_non_credit = any(line['quantity'] > 0 for line in invoice['lines'])
        
        # Apply minimum charge
        top_up = Decimal(0)
        if has_non_credit and subtotal < minimum['amount']:
            top_up = Decimal(minimum['amount']) - subtotal
        
        net_total = subtotal + top_up
        
        # Calculate taxes by tax class
        taxable_by_class = {}
        for lr in line_results:
            tc = lr['tax_class']
            taxable_by_class[tc] = taxable_by_class.get(tc, Decimal(0)) + lr['net']
        
        # Add top-up to its tax class
        if top_up > 0:
            tc = minimum['tax_class']
            taxable_by_class[tc] = taxable_by_class.get(tc, Decimal(0)) + top_up
        
        # Calculate tax amounts
        taxes_dict = {}
        for tc in taxable_by_class:
            taxable = taxable_by_class[tc]
            rate = tax_rates[tc]
            tax = taxable * Decimal(rate) / Decimal(10000)
            # Round away from zero for tax
            if tax >= 0:
                tax = tax.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            else:
                tax = tax.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            taxes_dict[tc] = tax
        
        # Sort tax classes
        sorted_taxes = sorted(taxes_dict.items())
        
        # Calculate total
        total = net_total + sum(t[1] for t in sorted_taxes)
        
        invoice_results.append({
            'invoice_id': invoice['id'],
            'customer_id': customer_id,
            'issued': invoice['issued'],
            'top_up': int(top_up),
            'net': int(net_total),
            'taxes': [[tc, int(tax)] for tc, tax in sorted_taxes],
            'total': int(total)
        })
    
    # Group by customer and sort
    customer_order = {c['id']: i for i, c in enumerate(data['customers'])}
    
    # Sort by customer order, then by date (newest first), then by original order
    invoice_results.sort(key=lambda x: (
        customer_order[x['customer_id']],
        (-datetime.strptime(x['issued'], '%Y-%m-%d').timestamp()),
        invoices.index(next(inv for inv in invoices if inv['id'] == x['invoice_id']))
    ))
    
    # Build output
    output = []
    for ir in invoice_results:
        output.append({
            'id': ir['invoice_id'],
            'top_up': ir['top_up'],
            'net': ir['net'],
            'taxes': ir['taxes'],
            'total': ir['total']
        })
    
    return output
