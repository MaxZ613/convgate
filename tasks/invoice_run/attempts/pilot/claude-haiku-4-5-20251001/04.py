import json
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from datetime import datetime

def solve(data):
    customers = {c["id"]: c["discount"] for c in data["customers"]}
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]
    
    # Process each invoice
    processed_invoices = []
    for inv_idx, invoice in enumerate(invoices):
        inv_id = invoice["id"]
        customer_id = invoice["customer"]
        issued = invoice["issued"]
        lines = invoice["lines"]
        
        customer_discount = customers[customer_id]
        
        # Calculate volume per product (excluding credit lines)
        product_volume = {}
        for line in lines:
            product = line["product"]
            quantity = line["quantity"]
            if quantity > 0:  # Exclude credit lines
                product_volume[product] = product_volume.get(product, 0) + quantity
        
        # Process each line
        processed_lines = []
        for line in lines:
            product = line["product"]
            quantity = line["quantity"]
            unit_price = line["unit_price"]
            tax_class = line["tax_class"]
            
            gross = quantity * unit_price
            
            # Volume discount (only for non-credit lines)
            volume_discount = Decimal(0)
            if quantity > 0:
                volume = product_volume[product]
                tier_discount = 0
                for tier in tiers:
                    up_to = tier["up_to"]
                    if up_to is None or volume <= up_to:
                        tier_discount = tier["discount"]
                        break
                volume_discount = Decimal(gross) * Decimal(tier_discount) / Decimal(10000)
                volume_discount = volume_discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
            
            # Customer discount (applies to all lines)
            after_volume = Decimal(gross) - volume_discount
            customer_discount_amount = after_volume * Decimal(customer_discount) / Decimal(10000)
            customer_discount_amount = customer_discount_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
            
            # Net amount
            net = gross - int(volume_discount) - int(customer_discount_amount)
            
            processed_lines.append({
                "gross": gross,
                "volume_discount": int(volume_discount),
                "customer_discount": int(customer_discount_amount),
                "net": net,
                "tax_class": tax_class
            })
        
        # Calculate subtotal
        subtotal = sum(line["net"] for line in processed_lines)
        
        # Check if invoice has only credit lines
        has_non_credit = any(line["quantity"] > 0 for line in lines)
        
        # Minimum charge
        top_up = 0
        if has_non_credit and subtotal < minimum["amount"]:
            top_up = minimum["amount"] - subtotal
        
        # Net amount
        net_amount = subtotal + top_up
        
        # Calculate taxes by tax class
        tax_by_class = {}
        for line in processed_lines:
            tax_class = line["tax_class"]
            if tax_class not in tax_by_class:
                tax_by_class[tax_class] = 0
            tax_by_class[tax_class] += line["net"]
        
        # Add top-up to its tax class
        if top_up > 0:
            if minimum["tax_class"] not in tax_by_class:
                tax_by_class[minimum["tax_class"]] = 0
            tax_by_class[minimum["tax_class"]] += top_up
        
        # Calculate tax amounts
        taxes = []
        for tax_class in sorted(tax_by_class.keys()):
            taxable = tax_by_class[tax_class]
            rate = tax_rates[tax_class]
            tax_amount = Decimal(taxable) * Decimal(rate) / Decimal(10000)
            # Round half away from zero for tax
            if tax_amount >= 0:
                tax_amount = tax_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            else:
                tax_amount = -((-tax_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            taxes.append([tax_class, int(tax_amount)])
        
        # Total
        total = net_amount + sum(t[1] for t in taxes)
        
        processed_invoices.append({
            "id": inv_id,
            "issued": issued,
            "customer": customer_id,
            "top_up": top_up,
            "net": net_amount,
            "taxes": taxes,
            "total": total,
            "original_index": inv_idx
        })
    
    # Group by customer and sort
    result = []
    for customer in data["customers"]:
        customer_invs = [inv for inv in processed_invoices if inv["customer"] == customer["id"]]
        # Sort by issued date (newest first), then by original order
        customer_invs.sort(key=lambda x: (-datetime.strptime(x["issued"], "%Y-%m-%d").timestamp(), x["original_index"]))
        
        for inv in customer_invs:
            result.append({
                "id": inv["id"],
                "top_up": inv["top_up"],
                "net": inv["net"],
                "taxes": inv["taxes"],
                "total": inv["total"]
            })
    
    return result
