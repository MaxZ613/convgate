import json
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    customers = {c['id']: c for c in data['customers']}
    tiers = data['tiers']
    tax_rates = data['tax_rates']
    minimum = data['minimum']
    invoices = data['invoices']
    
    def round_half_even(d):
        """Round to nearest cent, half to even"""
        return int(d.quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN))
    
    def round_half_away_from_zero(d):
        """Round to nearest cent, half away from zero"""
        if d >= 0:
            return int(d.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
        else:
            return -int((-d).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
    
    # Process each invoice
    invoice_results = []
    
    for invoice in invoices:
        # Calculate product volumes (non-credit lines only)
        volumes = defaultdict(int)
        for line in invoice['lines']:
            if line['quantity'] > 0:
                volumes[line['product']] += line['quantity']
        
        # Find tier discount for each product
        def get_tier_discount(volume):
            for tier in tiers:
                if tier['up_to'] is None or volume <= tier['up_to']:
                    return tier['discount']
            return tiers[-1]['discount']
        
        # Process each line
        line_results = []
        for line in invoice['lines']:
            gross = Decimal(line['quantity'] * line['unit_price'])
            
            # Volume discount (only for non-credit lines)
            volume_discount = Decimal(0)
            if line['quantity'] > 0:
                volume = volumes[line['product']]
                tier_discount = get_tier_discount(volume)
                volume_discount = (gross * Decimal(tier_discount) / Decimal(10000)).quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
            
            # Customer discount
            customer_id = invoice['customer']
            customer_discount_rate = customers[customer_id]['discount']
            after_volume = gross - Decimal(volume_discount)
            customer_discount = (after_volume * Decimal(customer_discount_rate) / Decimal(10000)).quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
            
            # Net amount
            net = gross - Decimal(volume_discount) - Decimal(customer_discount)
            
            line_results.append({
                'net': net,
                'tax_class': line['tax_class']
            })
        
        # Calculate subtotal
        subtotal = sum(lr['net'] for lr in line_results)
        
        # Determine top-up
        top_up = Decimal(0)
        has_non_credit = any(line['quantity'] > 0 for line in invoice['lines'])
        
        if has_non_credit and subtotal < Decimal(minimum['amount']):
            top_up = Decimal(minimum['amount']) - subtotal
        
        # Calculate taxable amounts by tax class
        taxable_amounts = defaultdict(Decimal)
        tax_classes_in_invoice = set()
        
        for lr in line_results:
            taxable_amounts[lr['tax_class']] += lr['net']
            tax_classes_in_invoice.add(lr['tax_class'])
        
        if top_up > 0:
            taxable_amounts[minimum['tax_class']] += top_up
            tax_classes_in_invoice.add(minimum['tax_class'])
        
        # Calculate taxes
        taxes_dict = {}
        for tax_class in sorted(tax_classes_in_invoice):
            taxable = taxable_amounts[tax_class]
            tax_rate = Decimal(tax_rates[tax_class])
            tax = taxable * tax_rate / Decimal(10000)
            taxes_dict[tax_class] = round_half_away_from_zero(tax)
        
        # Calculate totals
        net_amount = subtotal + top_up
        total = net_amount + sum(Decimal(t) for t in taxes_dict.values())
        
        result = {
            'id': invoice['id'],
            'top_up': int(top_up),
            'net': int(net_amount),
            'taxes': sorted([[tc, taxes_dict[tc]] for tc in taxes_dict.keys()]),
            'total': int(total)
        }
        invoice_results.append(result)
    
    # Group by customer and sort
    customer_invoices = defaultdict(list)
    for i, inv_result in enumerate(invoice_results):
        inv = invoices[i]
        customer_invoices[inv['customer']].append((i, inv_result, inv['issued']))
    
    final_results = []
    for customer in data['customers']:
        if customer['id'] in customer_invoices:
            # Sort by issued date (newest first), keeping input order for same date
            invs = customer_invoices[customer['id']]
            invs.sort(key=lambda x: (-x[2], x[0]))
            for _, inv_result, _ in invs:
                final_results.append(inv_result)
    
    return final_results
