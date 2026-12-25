from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from datetime import datetime

def solve(data):
    customers = {c["id"]: c for c in data["customers"]}
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]
    
    # Process each invoice
    processed = []
    for inv_idx, inv in enumerate(invoices):
        result = process_invoice(inv, customers, tiers, tax_rates, minimum, inv_idx)
        processed.append((inv["customer"], inv["issued"], inv_idx, result))
    
    # Group by customer and sort
    by_customer = {}
    for cust_id, issued, idx, result in processed:
        if cust_id not in by_customer:
            by_customer[cust_id] = []
        by_customer[cust_id].append((issued, idx, result))
    
    # Sort each customer's invoices: by date descending, then by original order
    for cust_id in by_customer:
        by_customer[cust_id].sort(key=lambda x: (-datetime.strptime(x[0], "%Y-%m-%d").timestamp(), x[1]))
    
    # Build output in customer order
    output = []
    for cust in data["customers"]:
        if cust["id"] in by_customer:
            for issued, idx, result in by_customer[cust["id"]]:
                output.append(result)
    
    return output

def process_invoice(inv, customers, tiers, tax_rates, minimum, inv_idx):
    cust_discount = customers[inv["customer"]]["discount"]
    
    # Calculate volume per product (excluding credit lines)
    volume_per_product = {}
    for line in inv["lines"]:
        if line["quantity"] > 0:
            product = line["product"]
            volume_per_product[product] = volume_per_product.get(product, 0) + line["quantity"]
    
    # Process lines
    lines_data = []
    has_non_credit = False
    
    for line in inv["lines"]:
        gross = Decimal(line["quantity"]) * Decimal(line["unit_price"])
        is_credit = line["quantity"] < 0
        
        if not is_credit:
            has_non_credit = True
        
        # Volume discount
        volume_discount = Decimal(0)
        if not is_credit:
            volume = volume_per_product[line["product"]]
            tier = find_tier(volume, tiers)
            tier_discount_bp = tier["discount"]
            volume_discount = (gross * Decimal(tier_discount_bp) / Decimal(10000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        # Customer discount (applied after volume discount)
        discounted_gross = gross - volume_discount
        cust_disc = (discounted_gross * Decimal(cust_discount) / Decimal(10000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        net = gross - volume_discount - cust_disc
        
        lines_data.append({
            "net": net,
            "tax_class": line["tax_class"],
            "is_credit": is_credit
        })
    
    # Calculate subtotal
    subtotal = sum(Decimal(l["net"]) for l in lines_data)
    
    # Minimum charge
    top_up = Decimal(0)
    if has_non_credit and subtotal < Decimal(minimum["amount"]):
        top_up = Decimal(minimum["amount"]) - subtotal
    
    # Net amount
    net_amount = subtotal + top_up
    
    # Collect tax classes
    tax_classes = set(l["tax_class"] for l in lines_data)
    if top_up > 0:
        tax_classes.add(minimum["tax_class"])
    
    # Calculate taxes
    taxes_dict = {}
    for tax_class in tax_classes:
        taxable = sum(Decimal(l["net"]) for l in lines_data if l["tax_class"] == tax_class)
        if top_up > 0 and tax_class == minimum["tax_class"]:
            taxable += top_up
        
        rate = Decimal(tax_rates[tax_class])
        tax = (taxable * rate / Decimal(10000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        taxes_dict[tax_class] = tax
    
    # Sort tax classes
    sorted_tax_classes = sorted(taxes_dict.keys(), key=lambda x: (x.isalpha(), x))
    
    taxes = [[tc, int(taxes_dict[tc] * 100)] for tc in sorted_tax_classes]
    
    # Calculate total
    total = int(net_amount * 100) + sum(t[1] for t in taxes)
    
    return {
        "id": inv["id"],
        "top_up": int(top_up * 100),
        "net": int(net_amount * 100),
        "taxes": taxes,
        "total": total
    }

def find_tier(volume, tiers):
    for tier in tiers:
        if tier["up_to"] is None or volume <= tier["up_to"]:
            return tier
    return tiers[-1]
