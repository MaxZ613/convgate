from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from datetime import datetime
from collections import defaultdict

def solve(data):
    customers = {c['id']: c for c in data['customers']}
    tiers = data['tiers']
    tax_rates = data['tax_rates']
    minimum = data['minimum']
    invoices = data['invoices']
    
    # Process each invoice
    invoice_results = {}
    
    for invoice in invoices:
        invoice_id = invoice['id']
        customer_id = invoice['customer']
        customer_discount_bp = customers[customer_id]['discount']
        
        # Calculate product volumes (excluding credit lines)
        product_volumes = defaultdict(int)
        for line in invoice['lines']:
            if line['quantity'] > 0:
                product_volumes[line['product']] += line['quantity']
        
        # Process lines
        line_results = []
        tax_class_amounts = defaultdict(Decimal)
        has_non_credit_line = False
        
        for line in invoice['lines']:
            product = line['product']
            quantity = line['quantity']
            unit_price = line['unit_price']
            tax_class = line['tax_class']
            
            gross_amount = Decimal(quantity * unit_price)
            
            # Volume discount (only for non-credit lines)
            volume_discount = Decimal(0)
            if quantity > 0:
                has_non_credit_line = True
                volume = product_volumes[product]
                # Find applicable tier
                tier_discount_bp = 0
                for tier in tiers:
                    if tier['up_to'] is None or volume <= tier['up_to']:
                        tier_discount_bp = tier['discount']
                        break
                # Round volume discount
                volume_discount = (gross_amount * Decimal(tier_discount_bp) / Decimal(10000)).quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
            
            # Customer discount (applies to all lines)
            after_volume = gross_amount - volume_discount
            customer_discount = (after_volume * Decimal(customer_discount_bp) / Decimal(10000)).quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
            
            # Net amount
            net_amount = gross_amount - volume_discount - customer_discount
            line_results.append((net_amount, tax_class))
            tax_class_amounts[tax_class] += net_amount
        
        # Calculate subtotal
        subtotal = sum(net for net, _ in line_results)
        
        # Minimum charge
        top_up = Decimal(0)
        if has_non_credit_line and subtotal < Decimal(minimum['amount']):
            top_up = Decimal(minimum['amount']) - subtotal
            tax_class_amounts[minimum['tax_class']] += top_up
        
        # Net (subtotal + top-up)
        net = subtotal + top_up
        
        # Calculate taxes
        taxes_dict = {}
        for tax_class in tax_class_amounts:
            taxable_amount = tax_class_amounts[tax_class]
            tax_rate_bp = tax_rates[tax_class]
            # Tax rounds away from zero for halves
            tax_amount = (taxable_amount * Decimal(tax_rate_bp) / Decimal(10000)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            taxes_dict[tax_class] = tax_amount
        
        # Only include tax classes that have lines or minimum top-up
        taxes_to_include = set()
        for _, tax_class in line_results:
            taxes_to_include.add(tax_class)
        if top_up > 0:
            taxes_to_include.add(minimum['tax_class'])
        
        # Sort tax classes (digits before letters, alphabetically)
        sorted_tax_classes = sorted(taxes_to_include, key=lambda x: (x.isalpha(), x))
        
        # Build taxes list
        taxes_list = [[tc, int(taxes_dict[tc])] for tc in sorted_tax_classes]
        
        # Total
        total = net + sum(Decimal(tax[1]) for tax in taxes_list)
        
        invoice_results[invoice_id] = {
            'id': invoice_id,
            'customer_id': customer_id,
            'issued': invoice['issued'],
            'top_up': int(top_up),
            'net': int(net),
            'taxes': taxes_list,
            'total': int(total)
        }
    
    # Group by customer and sort
    result_list = []
    for customer in data['customers']:
        customer_id = customer['id']
        customer_invoices = [inv for inv in invoices if inv['customer'] == customer_id]
        
        # Sort by issued date (newest first), then by original order
        sorted_invoices = sorted(
            enumerate(customer_invoices),
            key=lambda x: (x[1]['issued'], -x[0]),
            reverse=True
        )
        
        for _, invoice in sorted_invoices:
            result = invoice_results[invoice['id']]
            result_list.append({
                'id': result['id'],
                'top_up': result['top_up'],
                'net': result['net'],
                'taxes': result['taxes'],
                'total': result['total']
            })
    
    return result_list
