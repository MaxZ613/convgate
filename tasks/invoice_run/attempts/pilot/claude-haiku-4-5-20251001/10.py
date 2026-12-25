from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    customers = {c['id']: c for c in data['customers']}
    tiers = data['tiers']
    tax_rates = data['tax_rates']
    minimum = data['minimum']
    invoices = data['invoices']
    
    # Process each invoice
    processed_invoices = []
    for invoice in invoices:
        result = process_invoice(invoice, customers, tiers, tax_rates, minimum)
        processed_invoices.append((invoice['customer'], invoice['issued'], invoice, result))
    
    # Group by customer and sort
    by_customer = defaultdict(list)
    for customer_id, issued, invoice, result in processed_invoices:
        by_customer[customer_id].append((issued, invoice, result))
    
    output = []
    for customer in data['customers']:
        customer_id = customer['id']
        if customer_id in by_customer:
            # Sort by issued date (newest first), then keep input order
            invoices_list = by_customer[customer_id]
            invoices_list.sort(key=lambda x: x[0], reverse=True)
            for _, _, result in invoices_list:
                output.append(result)
    
    return output

def process_invoice(invoice, customers, tiers, tax_rates, minimum):
    customer_discount = customers[invoice['customer']]['discount']
    lines = invoice['lines']
    
    # Calculate volume per product (excluding credit lines)
    product_volume = defaultdict(int)
    for line in lines:
        if line['quantity'] > 0:
            product_volume[line['product']] += line['quantity']
    
    # Process each line
    processed_lines = []
    for line in lines:
        gross = line['quantity'] * line['unit_price']
        
        # Volume discount
        volume_discount = Decimal(0)
        if line['quantity'] > 0:  # No volume discount for credit lines
            volume = product_volume[line['product']]
            tier_discount = get_tier_discount(volume, tiers)
            volume_discount = Decimal(gross) * Decimal(tier_discount) / Decimal(10000)
            volume_discount = volume_discount.quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
        
        # Customer discount
        after_volume = Decimal(gross) - volume_discount
        customer_disc = after_volume * Decimal(customer_discount) / Decimal(10000)
        customer_disc = customer_disc.quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
        
        # Net amount
        net = Decimal(gross) - volume_discount - customer_disc
        
        processed_lines.append({
            'gross': gross,
            'volume_discount': volume_discount,
            'customer_discount': customer_disc,
            'net': net,
            'tax_class': line['tax_class']
        })
    
    # Calculate subtotal
    subtotal = sum(line['net'] for line in processed_lines)
    
    # Determine if invoice has only credit lines
    has_non_credit = any(line['gross'] > 0 for line in processed_lines)
    
    # Minimum charge
    top_up = Decimal(0)
    if has_non_credit and subtotal < minimum['amount']:
        top_up = Decimal(minimum['amount']) - subtotal
    
    # Net amount
    net_amount = subtotal + top_up
    
    # Calculate taxes by class
    taxable_by_class = defaultdict(Decimal)
    for line in processed_lines:
        taxable_by_class[line['tax_class']] += line['net']
    
    # Add top-up to its tax class
    if top_up > 0:
        taxable_by_class[minimum['tax_class']] += top_up
    
    # Calculate tax for each class
    taxes_dict = {}
    for tax_class in taxable_by_class:
        taxable = taxable_by_class[tax_class]
        rate = Decimal(tax_rates[tax_class])
        tax = taxable * rate / Decimal(10000)
        tax = tax.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        taxes_dict[tax_class] = tax
    
    # Include tax classes from lines even if no taxable amount
    for line in processed_lines:
        if line['tax_class'] not in taxes_dict:
            taxes_dict[line['tax_class']] = Decimal(0)
    
    # Sort tax classes
    sorted_taxes = sorted(taxes_dict.items())
    
    # Total
    total = net_amount + sum(tax for _, tax in sorted_taxes)
    
    return {
        'id': invoice['id'],
        'top_up': int(top_up),
        'net': int(net_amount),
        'taxes': [[tax_class, int(tax)] for tax_class, tax in sorted_taxes],
        'total': int(total)
    }

def get_tier_discount(volume, tiers):
    """Find the discount tier for a given volume."""
    for tier in tiers:
        if tier['up_to'] is None or volume <= tier['up_to']:
            return tier['discount']
    return tiers[-1]['discount']
