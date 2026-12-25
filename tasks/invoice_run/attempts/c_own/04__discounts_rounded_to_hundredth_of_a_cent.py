import json
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from collections import defaultdict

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
        processed_invoices.append(result)
    
    # Group by customer and sort
    customer_invoices = defaultdict(list)
    for idx, invoice in enumerate(processed_invoices):
        customer_id = data["invoices"][idx]["customer"]
        issued_date = data["invoices"][idx]["issued"]
        customer_invoices[customer_id].append((issued_date, idx, invoice))
    
    output = []
    for customer in data["customers"]:
        customer_id = customer["id"]
        if customer_id in customer_invoices:
            # Sort by issued date (newest first), then by original order
            invoices_list = customer_invoices[customer_id]
            invoices_list.sort(key=lambda x: (-int(x[0].replace("-", "")), x[1]))
            for _, _, invoice in invoices_list:
                output.append(invoice)
    
    return output

def process_invoice(invoice, customers, tiers, tax_rates, minimum):
    invoice_id = invoice["id"]
    customer_id = invoice["customer"]
    customer = customers[customer_id]
    customer_discount = customer["discount"]
    
    lines = invoice["lines"]
    
    # Calculate volume discount for each line
    # First, find volume per product (excluding credit lines)
    product_volumes = defaultdict(int)
    for line in lines:
        if line["quantity"] > 0:
            product_volumes[line["product"]] += line["quantity"]
    
    # Calculate line net amounts
    line_results = []
    for line in lines:
        gross = line["quantity"] * line["unit_price"]
        
        # Volume discount
        volume_discount = Decimal(0)
        if line["quantity"] > 0:  # No volume discount for credit lines
            volume = product_volumes[line["product"]]
            tier_discount = get_tier_discount(volume, tiers)
            volume_discount = Decimal(gross) * Decimal(tier_discount) / Decimal(10000)
            volume_discount = volume_discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        # Customer discount (applied after volume discount)
        after_volume = Decimal(gross) - volume_discount
        customer_disc = after_volume * Decimal(customer_discount) / Decimal(10000)
        customer_disc = customer_disc.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        # Net amount
        net = Decimal(gross) - volume_discount - customer_disc
        
        line_results.append({
            "net": net,
            "tax_class": line["tax_class"]
        })
    
    # Calculate subtotal
    subtotal = sum(lr["net"] for lr in line_results)
    
    # Determine top-up
    has_non_credit = any(line["quantity"] > 0 for line in lines)
    top_up = Decimal(0)
    if has_non_credit and subtotal < Decimal(minimum["amount"]):
        top_up = Decimal(minimum["amount"]) - subtotal
    
    # Net amount
    net_amount = subtotal + top_up
    
    # Calculate taxes by tax class
    taxable_by_class = defaultdict(Decimal)
    for lr in line_results:
        taxable_by_class[lr["tax_class"]] += lr["net"]
    
    # Add top-up to its tax class
    if top_up > 0:
        taxable_by_class[minimum["tax_class"]] += top_up
    
    # Calculate tax for each class
    taxes_dict = {}
    for tax_class in sorted(taxable_by_class.keys()):
        taxable = taxable_by_class[tax_class]
        rate = tax_rates[tax_class]
        tax = taxable * Decimal(rate) / Decimal(10000)
        tax = tax.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        taxes_dict[tax_class] = tax
    
    # Build taxes output (sorted by tax class)
    taxes_output = [[tc, int(taxes_dict[tc])] for tc in sorted(taxes_dict.keys())]
    
    # Calculate total
    total = net_amount + sum(taxes_dict.values())
    
    return {
        "id": invoice_id,
        "top_up": int(top_up),
        "net": int(net_amount),
        "taxes": taxes_output,
        "total": int(total)
    }

def get_tier_discount(volume, tiers):
    """Find the discount tier for a given volume"""
    for tier in tiers:
        if tier["up_to"] is None or volume <= tier["up_to"]:
            return tier["discount"]
    return tiers[-1]["discount"]
