import json
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP

def solve(data):
    customers = {c["id"]: c for c in data["customers"]}
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]
    
    # Process each invoice
    processed_invoices = []
    for invoice in invoices:
        result = process_invoice(invoice, customers, tiers, tax_rates, minimum)
        processed_invoices.append((invoice["customer"], invoice["issued"], result))
    
    # Group by customer and sort
    from collections import defaultdict
    by_customer = defaultdict(list)
    for customer_id, issued, result in processed_invoices:
        by_customer[customer_id].append((issued, result))
    
    # Sort by issued date (newest first) and maintain input order for same date
    for customer_id in by_customer:
        by_customer[customer_id].sort(key=lambda x: x[0], reverse=True)
    
    # Build output in customer order
    output = []
    for customer in data["customers"]:
        for issued, result in by_customer[customer["id"]]:
            output.append(result)
    
    return output

def process_invoice(invoice, customers, tiers, tax_rates, minimum):
    customer_discount = customers[invoice["customer"]]["discount"]
    lines = invoice["lines"]
    
    # Calculate volume per product (excluding credit lines)
    volume_per_product = {}
    for line in lines:
        if line["quantity"] > 0:
            product = line["product"]
            volume_per_product[product] = volume_per_product.get(product, 0) + line["quantity"]
    
    # Get tier discount for each product
    tier_discount_per_product = {}
    for product, volume in volume_per_product.items():
        for tier in tiers:
            if tier["up_to"] is None or volume <= tier["up_to"]:
                tier_discount_per_product[product] = tier["discount"]
                break
    
    # Calculate line amounts
    line_results = []
    tax_class_amounts = {}
    has_non_credit_line = False
    
    for line in lines:
        gross = line["quantity"] * line["unit_price"]
        
        # Volume discount (only for non-credit lines)
        if line["quantity"] > 0:
            has_non_credit_line = True
            volume_discount_bp = tier_discount_per_product.get(line["product"], 0)
            volume_discount = round_half_even(Decimal(gross) * Decimal(volume_discount_bp) / Decimal(10000))
        else:
            volume_discount = Decimal(0)
        
        # Customer discount (on all lines)
        after_volume = Decimal(gross) - volume_discount
        customer_discount_amt = round_half_even(after_volume * Decimal(customer_discount) / Decimal(10000))
        
        net = int(Decimal(gross) - volume_discount - customer_discount_amt)
        
        line_results.append({
            "net": net,
            "tax_class": line["tax_class"]
        })
        
        tax_class = line["tax_class"]
        tax_class_amounts[tax_class] = tax_class_amounts.get(tax_class, 0) + net
    
    # Calculate subtotal
    subtotal = sum(lr["net"] for lr in line_results)
    
    # Minimum charge
    top_up = 0
    if has_non_credit_line and subtotal < minimum["amount"]:
        top_up = minimum["amount"] - subtotal
        tax_class_amounts[minimum["tax_class"]] = tax_class_amounts.get(minimum["tax_class"], 0) + top_up
    
    net_total = subtotal + top_up
    
    # Calculate taxes
    taxes_dict = {}
    for tax_class in tax_class_amounts:
        taxable = tax_class_amounts[tax_class]
        tax_rate = tax_rates[tax_class]
        tax_amt = round_half_away_zero(Decimal(taxable) * Decimal(tax_rate) / Decimal(10000))
        taxes_dict[tax_class] = int(tax_amt)
    
    # Sort tax classes
    sorted_tax_classes = sorted(taxes_dict.keys())
    taxes_list = [[tc, taxes_dict[tc]] for tc in sorted_tax_classes]
    
    # Calculate total
    total = net_total + sum(t[1] for t in taxes_list)
    
    return {
        "id": invoice["id"],
        "top_up": top_up,
        "net": net_total,
        "taxes": taxes_list,
        "total": total
    }

def round_half_even(value):
    """Round to nearest cent, half to even"""
    return int(value.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))

def round_half_away_zero(value):
    """Round to nearest cent, half away from zero"""
    return int(value.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
