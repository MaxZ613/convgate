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
    for idx, invoice in enumerate(invoices):
        result = process_invoice(invoice, customers, tiers, tax_rates, minimum, idx)
        processed_invoices.append(result)
    
    # Group by customer and sort
    customer_invoices = defaultdict(list)
    for inv in processed_invoices:
        customer_invoices[inv["customer_id"]].append(inv)
    
    # Sort each customer's invoices by date (newest first), then by original order
    for cust_id in customer_invoices:
        customer_invoices[cust_id].sort(
            key=lambda x: (-datetime.strptime(x["issued"], "%Y-%m-%d").timestamp(), x["original_index"])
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

def process_invoice(invoice, customers, tiers, tax_rates, minimum, original_index):
    customer_id = invoice["customer"]
    customer_discount = Decimal(customers[customer_id]["discount"])
    
    # Calculate volume per product (excluding credit lines)
    volumes = defaultdict(int)
    for line in invoice["lines"]:
        if line["quantity"] > 0:
            volumes[line["product"]] += line["quantity"]
    
    # Get volume discount tier for a product
    def get_volume_discount(product):
        volume = volumes[product]
        for tier in tiers:
            if tier["up_to"] is None or volume <= tier["up_to"]:
                return Decimal(tier["discount"])
        return Decimal(0)
    
    # Process lines
    net_by_tax_class = defaultdict(Decimal)
    all_tax_classes = set()
    has_non_credit_line = False
    
    for line in invoice["lines"]:
        gross = Decimal(line["quantity"]) * Decimal(line["unit_price"])
        
        # Volume discount (only for non-credit lines)
        if line["quantity"] > 0:
            has_non_credit_line = True
            volume_disc_rate = get_volume_discount(line["product"])
            volume_disc = (gross * volume_disc_rate / Decimal(10000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        else:
            volume_disc = Decimal(0)
        
        # Customer discount
        after_volume = gross - volume_disc
        cust_disc = (after_volume * customer_discount / Decimal(10000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
        
        # Net amount
        net_line = gross - volume_disc - cust_disc
        net_by_tax_class[line["tax_class"]] += net_line
        all_tax_classes.add(line["tax_class"])
    
    # Subtotal
    subtotal = sum(net_by_tax_class.values())
    
    # Minimum charge
    top_up = Decimal(0)
    if has_non_credit_line and subtotal < Decimal(minimum["amount"]):
        top_up = Decimal(minimum["amount"]) - subtotal
        net_by_tax_class[minimum["tax_class"]] += top_up
        all_tax_classes.add(minimum["tax_class"])
    
    # Net total
    net_total = subtotal + top_up
    
    # Calculate taxes
    taxes_list = []
    total_tax = Decimal(0)
    for tax_class in sorted(all_tax_classes):
        taxable = net_by_tax_class[tax_class]
        tax_rate = Decimal(tax_rates[tax_class])
        tax_amount = (taxable * tax_rate / Decimal(10000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        taxes_list.append([tax_class, int(tax_amount)])
        total_tax += tax_amount
    
    total = net_total + total_tax
    
    return {
        "id": invoice["id"],
        "customer_id": customer_id,
        "issued": invoice["issued"],
        "original_index": original_index,
        "top_up": int(top_up),
        "net": int(net_total),
        "taxes": taxes_list,
        "total": int(total)
    }
