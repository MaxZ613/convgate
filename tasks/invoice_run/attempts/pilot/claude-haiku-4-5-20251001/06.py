from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from datetime import datetime
from collections import defaultdict

def solve(data):
    customers_data = {c["id"]: c for c in data["customers"]}
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]
    
    # Process each invoice
    processed_invoices = []
    for invoice in invoices:
        result = process_invoice(invoice, customers_data, tiers, tax_rates, minimum)
        processed_invoices.append(result)
    
    # Group by customer and sort
    customer_invoices = defaultdict(list)
    for idx, invoice in enumerate(processed_invoices):
        customer_id = data["invoices"][idx]["customer"]
        issued_date = data["invoices"][idx]["issued"]
        customer_invoices[customer_id].append((invoice, issued_date, idx))
    
    # Sort each customer's invoices: by date descending, then by original order
    for customer_id in customer_invoices:
        customer_invoices[customer_id].sort(
            key=lambda x: (x[1], -x[2]), reverse=True
        )
    
    # Build output in customer order
    output = []
    for customer in data["customers"]:
        if customer["id"] in customer_invoices:
            for invoice, _, _ in customer_invoices[customer["id"]]:
                output.append(invoice)
    
    return output

def process_invoice(invoice, customers_data, tiers, tax_rates, minimum):
    invoice_id = invoice["id"]
    customer_id = invoice["customer"]
    customer_discount_bp = customers_data[customer_id]["discount"]
    
    lines = invoice["lines"]
    
    # Calculate volume per product (excluding credit lines)
    product_volume = defaultdict(int)
    for line in lines:
        if line["quantity"] > 0:
            product_volume[line["product"]] += line["quantity"]
    
    # Process each line
    line_results = []
    tax_classes_used = set()
    
    for line in lines:
        gross = line["quantity"] * line["unit_price"]
        tax_class = line["tax_class"]
        tax_classes_used.add(tax_class)
        
        # Volume discount (only for non-credit lines)
        volume_discount = 0
        if line["quantity"] > 0:
            volume = product_volume[line["product"]]
            tier_discount_bp = get_tier_discount(volume, tiers)
            volume_discount = Decimal(gross) * Decimal(tier_discount_bp) / Decimal(10000)
            volume_discount = volume_discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        else:
            volume_discount = Decimal(0)
        
        # Customer discount (applies to all lines)
        after_volume = Decimal(gross) - volume_discount
        customer_discount = after_volume * Decimal(customer_discount_bp) / Decimal(10000)
        customer_discount = customer_discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        # Net amount
        net = Decimal(gross) - volume_discount - customer_discount
        
        line_results.append({
            "net": net,
            "tax_class": tax_class
        })
    
    # Calculate subtotal
    subtotal = sum(lr["net"] for lr in line_results)
    
    # Minimum charge
    top_up = Decimal(0)
    has_non_credit_lines = any(line["quantity"] > 0 for line in lines)
    
    if subtotal < Decimal(minimum["amount"]) and has_non_credit_lines:
        top_up = Decimal(minimum["amount"]) - subtotal
        tax_classes_used.add(minimum["tax_class"])
    
    # Net total
    net_total = subtotal + top_up
    
    # Calculate taxes
    taxable_amounts = defaultdict(Decimal)
    for lr in line_results:
        taxable_amounts[lr["tax_class"]] += lr["net"]
    
    if top_up > 0:
        taxable_amounts[minimum["tax_class"]] += top_up
    
    taxes_list = []
    for tax_class in sorted(tax_classes_used):
        taxable = taxable_amounts[tax_class]
        tax_rate_bp = tax_rates[tax_class]
        tax_amount = taxable * Decimal(tax_rate_bp) / Decimal(10000)
        
        # Round tax: half away from zero
        if tax_amount >= 0:
            tax_amount = tax_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            # For negative, ROUND_HALF_UP rounds away from zero
            tax_amount = tax_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        
        taxes_list.append([tax_class, int(tax_amount * 100)])
    
    # Total
    total_tax = sum(Decimal(t[1]) / 100 for t in taxes_list)
    total = int((net_total + total_tax) * 100)
    
    return {
        "id": invoice_id,
        "top_up": int(top_up * 100),
        "net": int(net_total * 100),
        "taxes": taxes_list,
        "total": total
    }

def get_tier_discount(volume, tiers):
    """Find the discount for a given volume"""
    for tier in tiers:
        if tier["up_to"] is None or volume <= tier["up_to"]:
            return tier["discount"]
    return tiers[-1]["discount"]
