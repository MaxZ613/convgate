from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from datetime import datetime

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
        processed_invoices.append(result)
    
    # Group by customer and sort
    by_customer = {}
    for i, invoice in enumerate(processed_invoices):
        customer_id = data['invoices'][i]['customer']
        if customer_id not in by_customer:
            by_customer[customer_id] = []
        by_customer[customer_id].append((i, invoice))
    
    # Sort each customer's invoices by date (newest first), maintaining input order for same date
    result_invoices = []
    for customer in data['customers']:
        if customer['id'] in by_customer:
            invoices_for_customer = by_customer[customer['id']]
            # Sort by date descending, then by original order
            invoices_for_customer.sort(
                key=lambda x: (datetime.strptime(data['invoices'][x[0]]['issued'], '%Y-%m-%d'), -x[0]),
                reverse=True
            )
            result_invoices.extend([inv for _, inv in invoices_for_customer])
    
    return result_invoices

def process_invoice(invoice, customers, tiers, tax_rates, minimum):
    customer = customers[invoice['customer']]
    
    # Calculate volumes per product (excluding credit lines)
    volumes = {}
    for line in invoice['lines']:
        if line['quantity'] > 0:
            volumes[line['product']] = volumes.get(line['product'], 0) + line['quantity']
    
    # Process each line
    lines_data = []
    for line in invoice['lines']:
        gross = line['quantity'] * line['unit_price']
        
        # Volume discount
        volume_discount = Decimal(0)
        if line['quantity'] > 0 and line['product'] in volumes:
            volume = volumes[line['product']]
            tier_discount = get_tier_discount(volume, tiers)
            volume_discount = Decimal(gross) * Decimal(tier_discount) / Decimal(10000)
            volume_discount = volume_discount.quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
        
        # Customer discount
        after_volume = Decimal(gross) - volume_discount
        customer_discount = after_volume * Decimal(customer['discount']) / Decimal(10000)
        customer_discount = customer_discount.quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)
        
        net = Decimal(gross) - volume_discount - customer_discount
        lines_data.append({
            'net': net,
            'tax_class': line['tax_class']
        })
    
    # Calculate subtotal
    subtotal = sum(Decimal(line['net']) for line in lines_data)
    
    # Minimum charge
    top_up = Decimal(0)
    has_non_credit = any(invoice['lines'][i]['quantity'] > 0 for i in range(len(invoice['lines'])))
    
    if has_non_credit and subtotal < Decimal(minimum['amount']):
        top_up = Decimal(minimum['amount']) - subtotal
    
    net_total = subtotal + top_up
    
    # Calculate taxes by tax class
    tax_by_class = {}
    for line in lines_data:
        tax_class = line['tax_class']
        if tax_class not in tax_by_class:
            tax_by_class[tax_class] = Decimal(0)
        tax_by_class[tax_class] += line['net']
    
    # Add top-up to appropriate tax class
    if top_up > 0:
        min_tax_class = minimum['tax_class']
        if min_tax_class not in tax_by_class:
            tax_by_class[min_tax_class] = Decimal(0)
        tax_by_class[min_tax_class] += top_up
    
    # Calculate tax amounts
    taxes = []
    total_tax = Decimal(0)
    for tax_class in sorted(tax_by_class.keys()):
        taxable = tax_by_class[tax_class]
        tax_amount = taxable * Decimal(tax_rates[tax_class]) / Decimal(10000)
        tax_amount = tax_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        taxes.append([tax_class, int(tax_amount * 100)])
        total_tax += tax_amount
    
    total = int(net_total * 100) + int(total_tax * 100)
    
    return {
        'id': invoice['id'],
        'top_up': int(top_up * 100),
        'net': int(net_total * 100),
        'taxes': taxes,
        'total': total
    }

def get_tier_discount(volume, tiers):
    for tier in tiers:
        if tier['up_to'] is None or volume <= tier['up_to']:
            return tier['discount']
    return tiers[-1]['discount']
