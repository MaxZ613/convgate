from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from datetime import datetime
from collections import defaultdict

def solve(data):
    customers = {c["id"]: c["discount"] for c in data["customers"]}
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]
    
    # Process each invoice
    invoice_results = {}
    for invoice in invoices:
        invoice_id = invoice["id"]
        customer_id = invoice["customer"]
        customer_discount = customers[customer_id]
        
        # Calculate line amounts
        processed_lines = []
        product_volumes = defaultdict(int)
        
        # First pass: calculate volumes for non-credit lines
        for line in invoice["lines"]:
            if line["quantity"] > 0:
                product_volumes[line["product"]] += line["quantity"]
        
        # Second pass: calculate discounts and net amounts
        for line in invoice["lines"]:
            product = line["product"]
            quantity = line["quantity"]
            unit_price = line["unit_price"]
            tax_class = line["tax_class"]
            
            gross = quantity * unit_price
            
            # Volume discount
            volume_discount = Decimal(0)
            if quantity > 0:  # No volume discount for credit lines
                volume = product_volumes[product]
                tier_discount = 0
                for tier in tiers:
                    if tier["up_to"] is None or volume <= tier["up_to"]:
                        tier_discount = tier["discount"]
                        break
                volume_discount = Decimal(gross) * Decimal(tier_discount) / Decimal(10000)
                volume_discount = volume_discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
            
            # Customer discount
            customer_disc = Decimal(gross) - volume_discount
            customer_disc = customer_disc * Decimal(customer_discount) / Decimal(10000)
            customer_disc = customer_disc.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
            
            net = Decimal(gross) - volume_discount - customer_disc
            
            processed_lines.append({
                "net": net,
                "tax_class": tax_class,
                "quantity": quantity
            })
        
        # Calculate subtotal
        subtotal = sum(line["net"] for line in processed_lines)
        
        # Determine if there are any non-credit lines
        has_non_credit = any(line["quantity"] > 0 for line in invoice["lines"])
        
        # Calculate top-up
        top_up = Decimal(0)
        if has_non_credit and subtotal < minimum["amount"]:
            top_up = Decimal(minimum["amount"]) - subtotal
        
        # Calculate net amount
        net_amount = subtotal + top_up
        
        # Calculate taxes by class
        tax_by_class = defaultdict(Decimal)
        classes_in_invoice = set()
        
        for line in processed_lines:
            tax_class = line["tax_class"]
            classes_in_invoice.add(tax_class)
            tax_by_class[tax_class] += line["net"]
        
        if top_up > 0:
            classes_in_invoice.add(minimum["tax_class"])
            tax_by_class[minimum["tax_class"]] += top_up
        
        # Calculate tax amounts
        taxes = []
        for tax_class in sorted(classes_in_invoice):
            taxable = tax_by_class[tax_class]
            rate = tax_rates[tax_class]
            tax_amount = taxable * Decimal(rate) / Decimal(10000)
            # Round half away from zero
            if tax_amount >= 0:
                tax_amount = tax_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            else:
                tax_amount = -((-tax_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            taxes.append([tax_class, int(tax_amount * 100)])
        
        # Calculate total
        total = net_amount + sum(Decimal(t[1]) / 100 for t in taxes)
        
        invoice_results[invoice_id] = {
            "id": invoice_id,
            "issued": invoice["issued"],
            "customer": customer_id,
            "top_up": int(top_up * 100),
            "net": int(net_amount * 100),
            "taxes": taxes,
            "total": int(total * 100)
        }
    
    # Group by customer and sort
    result = []
    for customer in data["customers"]:
        customer_id = customer["id"]
        customer_invoices = [inv for inv in invoices if inv["customer"] == customer_id]
        
        # Sort by issued date (newest first), then by original order
        sorted_invoices = sorted(
            enumerate(customer_invoices),
            key=lambda x: (x[1]["issued"], -x[0]),
            reverse=True
        )
        
        for _, invoice in sorted_invoices:
            result.append(invoice_results[invoice["id"]])
    
    return result
