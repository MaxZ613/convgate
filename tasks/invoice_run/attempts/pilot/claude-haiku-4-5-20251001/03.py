from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from datetime import datetime

def solve(data):
    customers = {c['id']: c for c in data['customers']}
    tiers = data['tiers']
    tax_rates = data['tax_rates']
    minimum = data['minimum']
    invoices = data['invoices']
    
    # Process each invoice with input order tracking
    processed_invoices = []
    for input_order, invoice in enumerate(invoices):
        result = process_invoice(invoice, customers, tiers, tax_rates, minimum, input_order)
        processed_invoices.append(result)
    
    # Group by customer
    customer_invoices = {}
    for inv in processed_invoices:
        customer_id = inv['customer_id']
        if customer_id not in customer_invoices:
            customer_invoices[customer_id] = []
        customer_invoices[customer_id].append(inv)
    
    # Sort invoices within each customer: by issued date (newest first), then by input order
    for customer_id in customer_invoices:
        invs = customer_invoices[customer_id]
        invs.sort(key=lambda x: (-datetime.strptime(x['issued'], '%Y-%m-%d').toordinal(), x['input_order']))
    
    # Build output in customer order
    output = []
    for customer in data['customers']:
        if customer['id'] in customer_invoices:
            for inv in customer_invoices[customer['id']]:
                output.append({
                    'id': inv['id'],
                    'top_up': inv['top_up'],
                    'net': inv['net'],
                    'taxes': inv['taxes'],
                    'total': inv['total']
                })
    
    return output

def process_invoice(invoice, customers, tiers, tax_rates, minimum, input_order):
    invoice_id = invoice['id']
    customer_id = invoice['customer']
    issued = invoice['issued']
    lines = invoice['lines']
    
    customer_discount = Decimal(customers[customer_id]['discount'])
    
    # Calculate volume discounts per product
    volumes = {}
    for line in lines:
        if line['quantity'] > 0:  # Credit lines excluded
            product = line['product']
            volumes[product] = volumes.get(product, 0) + line['quantity']
    
    # Process each line
    processed_lines = []
    tax_classes_used = set()
    
    for line in lines:
        gross = Decimal(line['quantity'] * line['unit_price'])
        tax_class = line['tax_class']
        tax_classes_used.add(tax_class)
        
        # Volume discount
        volume_discount = Decimal(0)
        if line['quantity'] > 0:  # No volume discount for credit lines
            product = line['product']
            volume = volumes[product]
            tier_discount = get_tier_discount(volume, tiers)
            volume_discount = (gross * Decimal(tier_discount) / Decimal(10000)).quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
        
        # Customer discount
        after_volume = gross - volume_discount
        customer_disc = (after_volume * customer_discount / Decimal(10000)).quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
        
        net = gross - volume_discount - customer_disc
        
        processed_lines.append({
            'net': net,
            'tax_class': tax_class,
            'is_credit': line['quantity'] < 0
        })
    
    # Calculate subtotal
    subtotal = sum(line['net'] for line in processed_lines)
    
    # Calculate top-up
    top_up = Decimal(0)
    has_non_credit = any(not line['is_credit'] for line in processed_lines)
    
    if has_non_credit and subtotal < Decimal(minimum['amount']):
        top_up = Decimal(minimum['amount']) - subtotal
        tax_classes_used.add(minimum['tax_class'])
    
    # Calculate taxable amounts per class
    taxable = {}
    for line in processed_lines:
        tax_class = line['tax_class']
        if tax_class not in taxable:
            taxable[tax_class] = Decimal(0)
        taxable[tax_class] += line['net']
    
    if top_up > 0:
        min_class = minimum['tax_class']
        if min_class not in taxable:
            taxable[min_class] = Decimal(0)
        taxable[min_class] += top_up
    
    # Calculate taxes
    taxes_list = []
    for tax_class in sorted(tax_classes_used):
        taxable_amount = taxable.get(tax_class, Decimal(0))
        tax_rate = Decimal(tax_rates[tax_class])
        tax = (taxable_amount * tax_rate / Decimal(10000)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        taxes_list.append([tax_class, int(tax)])
    
    # Calculate total
    net_amount = subtotal + top_up
    total_tax = sum(Decimal(t[1]) for t in taxes_list)
    total = net_amount + total_tax
    
    return {
        'id': invoice_id,
        'customer_id': customer_id,
        'issued': issued,
        'input_order': input_order,
        'top_up': int(top_up),
        'net': int(net_amount),
        'taxes': taxes_list,
        'total': int(total)
    }

def get_tier_discount(volume, tiers):
    for tier in tiers:
        if tier['up_to'] is None or volume <= tier['up_to']:
            return tier['discount']
    return tiers[-1]['discount']
