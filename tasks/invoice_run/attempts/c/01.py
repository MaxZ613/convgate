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
    
    # Sort each customer's invoices by issued date (newest first), maintaining input order for same day
    for customer_id in by_customer:
        invoices_list = by_customer[customer_id]
        # Stable sort by issued date descending
        invoices_list.sort(key=lambda x: x[0], reverse=True)
    
    # Build output in customer order
    output = []
    for customer in data["customers"]:
        for issued, result in by_customer[customer["id"]]:
            output.append(result)
    
    return output

def process_invoice(invoice, customers, tiers, tax_rates, minimum):
    invoice_id = invoice["id"]
    customer_id = invoice["customer"]
    customer_discount_bp = customers[customer_id]["discount"]
    
    # Calculate volume per product (excluding credit lines)
    volumes = {}
    for line in invoice["lines"]:
        if line["quantity"] > 0:
            product = line["product"]
            volumes[product] = volumes.get(product, 0) + line["quantity"]
    
    # Process lines
    net_total = Decimal(0)
    line_amounts = []
    tax_class_amounts = defaultdict(lambda: Decimal(0))
    has_non_credit_line = False
    
    for line in invoice["lines"]:
        product = line["product"]
        quantity = line["quantity"]
        unit_price = line["unit_price"]
        tax_class = line["tax_class"]
        
        gross = Decimal(quantity * unit_price)
        
        # Volume discount (only for non-credit lines)
        if quantity > 0:
            has_non_credit_line = True
            volume = volumes[product]
            volume_discount_bp = get_volume_discount(volume, tiers)
            volume_discount = (gross * Decimal(volume_discount_bp) / Decimal(10000)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_EVEN
            )
        else:
            volume_discount = Decimal(0)
        
        # Customer discount
        after_volume = gross - volume_discount
        customer_discount = (after_volume * Decimal(customer_discount_bp) / Decimal(10000)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_EVEN
        )
        
        net = gross - volume_discount - customer_discount
        net_total += net
        
        line_amounts.append((tax_class, net))
        tax_class_amounts[tax_class] += net
    
    # Minimum charge
    top_up = Decimal(0)
    if has_non_credit_line and net_total < Decimal(minimum["amount"]):
        top_up = Decimal(minimum["amount"]) - net_total
        net_total = Decimal(minimum["amount"])
        tax_class_amounts[minimum["tax_class"]] += top_up
    
    # Calculate taxes
    taxes_dict = {}
    for tax_class in tax_class_amounts:
        taxable = tax_class_amounts[tax_class]
        tax_rate = tax_rates[tax_class]
        tax = (taxable * Decimal(tax_rate) / Decimal(10000)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        taxes_dict[tax_class] = tax
    
    # Sort tax classes
    sorted_tax_classes = sorted(taxes_dict.keys())
    taxes_list = [[tc, int(taxes_dict[tc])] for tc in sorted_tax_classes]
    
    # Calculate total
    total = net_total + sum(taxes_dict.values())
    
    return {
        "id": invoice_id,
        "top_up": int(top_up),
        "net": int(net_total),
        "taxes": taxes_list,
        "total": int(total)
    }

def get_volume_discount(volume, tiers):
    """Find the discount tier for a given volume."""
    for tier in tiers:
        up_to = tier["up_to"]
        if up_to is None or volume <= up_to:
            return tier["discount"]
    return tiers[-1]["discount"]

# Handle defaultdict import
from collections import defaultdict
