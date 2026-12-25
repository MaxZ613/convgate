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
    for idx, inv in enumerate(invoices):
        result = process_invoice(inv, customers, tiers, tax_rates, minimum)
        result["original_index"] = idx
        processed_invoices.append(result)
    
    # Group by customer and sort
    customer_invoices = defaultdict(list)
    for inv_result in processed_invoices:
        customer_id = inv_result["customer_id"]
        customer_invoices[customer_id].append(inv_result)
    
    # Sort each customer's invoices by date (newest first), then by original order
    for customer_id in customer_invoices:
        customer_invoices[customer_id].sort(
            key=lambda x: (-x["issued"], x["original_index"])
        )
    
    # Build output in customer order
    output = []
    for customer in data["customers"]:
        for inv in customer_invoices.get(customer["id"], []):
            output.append({
                "id": inv["id"],
                "top_up": inv["top_up"],
                "net": inv["net"],
                "taxes": inv["taxes"],
                "total": inv["total"]
            })
    
    return output

def process_invoice(inv, customers, tiers, tax_rates, minimum):
    customer_discount = customers[inv["customer"]]["discount"]
    
    # Calculate volume per product (excluding credit lines)
    volumes = defaultdict(int)
    for line in inv["lines"]:
        if line["quantity"] > 0:
            volumes[line["product"]] += line["quantity"]
    
    # Process lines
    lines_data = []
    tax_classes_used = set()
    
    for line in inv["lines"]:
        product = line["product"]
        quantity = line["quantity"]
        unit_price = line["unit_price"]
        tax_class = line["tax_class"]
        
        gross = Decimal(quantity * unit_price)
        
        # Volume discount (only for non-credit lines)
        if quantity > 0:
            volume = volumes[product]
            volume_discount_rate = get_tier_discount(volume, tiers)
            volume_discount = (gross * Decimal(volume_discount_rate) / Decimal(10000)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_EVEN
            )
        else:
            volume_discount = Decimal(0)
        
        # Customer discount
        after_volume = gross - volume_discount
        customer_discount_amt = (after_volume * Decimal(customer_discount) / Decimal(10000)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_EVEN
        )
        
        net = gross - volume_discount - customer_discount_amt
        
        lines_data.append({
            "net": net,
            "tax_class": tax_class
        })
        tax_classes_used.add(tax_class)
    
    # Calculate subtotal
    subtotal = sum(line["net"] for line in lines_data)
    
    # Minimum charge
    has_non_credit = any(line["quantity"] > 0 for line in inv["lines"])
    top_up = Decimal(0)
    if has_non_credit and subtotal < Decimal(minimum["amount"]):
        top_up = Decimal(minimum["amount"]) - subtotal
        tax_classes_used.add(minimum["tax_class"])
    
    net = subtotal + top_up
    
    # Calculate taxes
    taxable_amounts = defaultdict(Decimal)
    for line in lines_data:
        taxable_amounts[line["tax_class"]] += line["net"]
    
    if top_up > 0:
        taxable_amounts[minimum["tax_class"]] += top_up
    
    taxes_list = []
    for tax_class in sorted(tax_classes_used):
        taxable = taxable_amounts[tax_class]
        tax_rate = Decimal(tax_rates[tax_class])
        tax = (taxable * tax_rate / Decimal(10000)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        taxes_list.append([tax_class, int(tax * 100)])
    
    total = int(net * 100) + sum(t[1] for t in taxes_list)
    
    return {
        "id": inv["id"],
        "customer_id": inv["customer"],
        "issued": inv["issued"],
        "top_up": int(top_up * 100),
        "net": int(net * 100),
        "taxes": taxes_list,
        "total": total
    }

def get_tier_discount(volume, tiers):
    for tier in tiers:
        if tier["up_to"] is None or volume <= tier["up_to"]:
            return tier["discount"]
    return tiers[-1]["discount"]
