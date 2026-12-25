import json
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from datetime import datetime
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
        issued = data["invoices"][idx]["issued"]
        customer_invoices[customer_id].append((issued, idx, invoice))
    
    # Sort by customer order, then by issued date (newest first), then by input order
    final_invoices = []
    for customer in data["customers"]:
        cust_id = customer["id"]
        if cust_id in customer_invoices:
            cust_invs = customer_invoices[cust_id]
            cust_invs.sort(key=lambda x: (-datetime.fromisoformat(x[0]).toordinal(), x[1]))
            final_invoices.extend([inv for _, _, inv in cust_invs])
    
    return final_invoices

def process_invoice(invoice, customers, tiers, tax_rates, minimum):
    customer = customers[invoice["customer"]]
    lines = invoice["lines"]
    
    # Calculate volume per product (excluding credit lines)
    volume_per_product = defaultdict(int)
    for line in lines:
        if line["quantity"] > 0:
            volume_per_product[line["product"]] += line["quantity"]
    
    # Get volume discount tier for each product
    def get_tier_discount(volume):
        for tier in tiers:
            if tier["up_to"] is None or volume <= tier["up_to"]:
                return tier["discount"]
        return tiers[-1]["discount"]
    
    # Process each line
    line_results = []
    for line in lines:
        gross = line["quantity"] * line["unit_price"]
        
        # Volume discount (only for non-credit lines)
        if line["quantity"] > 0:
            volume = volume_per_product[line["product"]]
            tier_discount_bp = get_tier_discount(volume)
            volume_discount = Decimal(gross) * Decimal(tier_discount_bp) / Decimal(10000)
            volume_discount = volume_discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        else:
            volume_discount = Decimal(0)
        
        # Customer discount
        after_volume = Decimal(gross) - volume_discount
        customer_discount = after_volume * Decimal(customer["discount"]) / Decimal(10000)
        customer_discount = customer_discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        # Net amount
        net = Decimal(gross) - volume_discount - customer_discount
        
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
    net = subtotal + top_up
    
    # Calculate taxes by tax class
    taxable_by_class = defaultdict(Decimal)
    for lr in line_results:
        taxable_by_class[lr["tax_class"]] += lr["net"]
    
    if top_up > 0:
        taxable_by_class[minimum["tax_class"]] += top_up
    
    # Calculate tax for each class
    taxes_dict = {}
    for tax_class in taxable_by_class:
        taxable = taxable_by_class[tax_class]
        rate = Decimal(tax_rates[tax_class])
        tax = taxable * rate / Decimal(10000)
        tax = tax.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        taxes_dict[tax_class] = tax
    
    # Include tax classes from lines even if no taxable amount (if top_up adds it)
    for lr in line_results:
        if lr["tax_class"] not in taxes_dict:
            taxes_dict[lr["tax_class"]] = Decimal(0)
    
    # Sort tax classes
    sorted_classes = sorted(taxes_dict.keys())
    taxes_list = [[tc, int(taxes_dict[tc])] for tc in sorted_classes]
    
    # Total
    total = net + sum(Decimal(t[1]) for t in taxes_list)
    
    return {
        "id": invoice["id"],
        "top_up": int(top_up),
        "net": int(net),
        "taxes": taxes_list,
        "total": int(total)
    }
