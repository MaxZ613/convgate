import json
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from datetime import datetime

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
    customer_invoices = {}
    for customer_id, issued, result in processed_invoices:
        if customer_id not in customer_invoices:
            customer_invoices[customer_id] = []
        customer_invoices[customer_id].append((issued, result))
    
    # Sort each customer's invoices by date (newest first), maintaining input order for same date
    for customer_id in customer_invoices:
        invoice_list = customer_invoices[customer_id]
        # Create list with original indices
        indexed = [(i, issued, result) for i, (issued, result) in enumerate(invoice_list)]
        # Sort by date descending, then by original index
        indexed.sort(key=lambda x: (datetime.strptime(x[1], "%Y-%m-%d"), -x[0]), reverse=True)
        customer_invoices[customer_id] = [result for _, _, result in indexed]
    
    # Build output in customer order
    output = []
    for customer in data["customers"]:
        if customer["id"] in customer_invoices:
            output.extend(customer_invoices[customer["id"]])
    
    return output

def process_invoice(invoice, customers, tiers, tax_rates, minimum):
    customer_discount_bp = customers[invoice["customer"]]["discount"]
    lines = invoice["lines"]
    
    # Calculate volume per product (excluding credit lines)
    volumes = {}
    for line in lines:
        if line["quantity"] > 0:
            volumes[line["product"]] = volumes.get(line["product"], 0) + line["quantity"]
    
    # Process each line
    processed_lines = []
    for line in lines:
        gross = Decimal(line["quantity"] * line["unit_price"])
        
        # Volume discount
        volume_discount = Decimal(0)
        if line["quantity"] > 0:  # No volume discount for credit lines
            product_volume = volumes[line["product"]]
            tier_discount_bp = get_tier_discount(product_volume, tiers)
            volume_discount = (gross * Decimal(tier_discount_bp) / Decimal(10000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        # Customer discount
        after_volume = gross - volume_discount
        customer_discount = (after_volume * Decimal(customer_discount_bp) / Decimal(10000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        net = gross - volume_discount - customer_discount
        
        processed_lines.append({
            "net": net,
            "tax_class": line["tax_class"]
        })
    
    # Calculate subtotal
    subtotal = sum(line["net"] for line in processed_lines)
    
    # Determine if invoice has only credit lines
    has_non_credit = any(line["quantity"] > 0 for line in lines)
    
    # Minimum charge top-up
    top_up = Decimal(0)
    if has_non_credit and subtotal < Decimal(minimum["amount"]):
        top_up = Decimal(minimum["amount"]) - subtotal
    
    net_total = subtotal + top_up
    
    # Calculate taxes by class
    tax_by_class = {}
    for line in processed_lines:
        tax_class = line["tax_class"]
        if tax_class not in tax_by_class:
            tax_by_class[tax_class] = Decimal(0)
        tax_by_class[tax_class] += line["net"]
    
    # Add top-up to minimum tax class if applicable
    if top_up > 0:
        min_class = minimum["tax_class"]
        if min_class not in tax_by_class:
            tax_by_class[min_class] = Decimal(0)
        tax_by_class[min_class] += top_up
    
    # Calculate tax amounts
    taxes = []
    total_tax = Decimal(0)
    for tax_class in sorted(tax_by_class.keys()):
        taxable = tax_by_class[tax_class]
        rate_bp = tax_rates[tax_class]
        tax_amount = (taxable * Decimal(rate_bp) / Decimal(10000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        taxes.append([tax_class, int(tax_amount * 100)])
        total_tax += tax_amount
    
    total = net_total + total_tax
    
    return {
        "id": invoice["id"],
        "top_up": int(top_up * 100),
        "net": int(net_total * 100),
        "taxes": taxes,
        "total": int(total * 100)
    }

def get_tier_discount(volume, tiers):
    for tier in tiers:
        if tier["up_to"] is None or volume <= tier["up_to"]:
            return tier["discount"]
    return tiers[-1]["discount"]
