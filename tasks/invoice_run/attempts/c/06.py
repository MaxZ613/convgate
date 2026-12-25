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
    for i, invoice in enumerate(processed_invoices):
        customer_id = data["invoices"][i]["customer"]
        issued_date = datetime.strptime(data["invoices"][i]["issued"], "%Y-%m-%d")
        customer_invoices[customer_id].append((issued_date, i, invoice))
    
    # Sort each customer's invoices by date (newest first), then by original order
    for customer_id in customer_invoices:
        customer_invoices[customer_id].sort(key=lambda x: (-x[0].timestamp(), x[1]))
    
    # Build output in customer order
    output = []
    for customer in data["customers"]:
        customer_id = customer["id"]
        for _, _, invoice in customer_invoices[customer_id]:
            output.append(invoice)
    
    return output

def process_invoice(invoice, customers, tiers, tax_rates, minimum):
    invoice_id = invoice["id"]
    customer_id = invoice["customer"]
    customer_discount_bp = customers[customer_id]["discount"]
    lines = invoice["lines"]
    
    # Calculate volume per product (excluding credit lines)
    product_volume = defaultdict(int)
    for line in lines:
        if line["quantity"] > 0:
            product_volume[line["product"]] += line["quantity"]
    
    # Get volume discount tier for each product
    def get_volume_discount_bp(product):
        volume = product_volume[product]
        for tier in tiers:
            if tier["up_to"] is None or volume <= tier["up_to"]:
                return tier["discount"]
        return tiers[-1]["discount"]
    
    # Process each line
    processed_lines = []
    for line in lines:
        gross = Decimal(line["quantity"] * line["unit_price"])
        
        # Volume discount (not for credit lines)
        if line["quantity"] > 0:
            volume_discount_bp = get_volume_discount_bp(line["product"])
        else:
            volume_discount_bp = 0
        
        volume_discount = (gross * Decimal(volume_discount_bp) / Decimal(10000)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_EVEN
        )
        
        # Customer discount (after volume discount)
        after_volume = gross - volume_discount
        customer_discount = (after_volume * Decimal(customer_discount_bp) / Decimal(10000)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_EVEN
        )
        
        net = gross - volume_discount - customer_discount
        
        processed_lines.append({
            "net": net,
            "tax_class": line["tax_class"]
        })
    
    # Calculate subtotal
    subtotal = sum(line["net"] for line in processed_lines)
    
    # Determine if invoice has only credit lines
    has_non_credit = any(line["quantity"] > 0 for line in invoice["lines"])
    
    # Calculate top-up
    if subtotal < Decimal(minimum["amount"]) and has_non_credit:
        top_up = Decimal(minimum["amount"]) - subtotal
    else:
        top_up = Decimal(0)
    
    net_amount = subtotal + top_up
    
    # Calculate taxes by class
    tax_by_class = defaultdict(Decimal)
    classes_with_lines = set()
    
    for line in processed_lines:
        classes_with_lines.add(line["tax_class"])
        tax_by_class[line["tax_class"]] += line["net"]
    
    # Add top-up to appropriate tax class
    if top_up > 0:
        tax_by_class[minimum["tax_class"]] += top_up
        classes_with_lines.add(minimum["tax_class"])
    
    # Calculate tax amounts
    taxes_list = []
    for tax_class in sorted(classes_with_lines):
        taxable = tax_by_class[tax_class]
        tax_rate = Decimal(tax_rates[tax_class])
        tax_amount = (taxable * tax_rate / Decimal(10000)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        taxes_list.append([tax_class, int(tax_amount * 100)])
    
    # Calculate total
    total = net_amount + sum(Decimal(t[1]) / 100 for t in taxes_list)
    
    return {
        "id": invoice_id,
        "top_up": int(top_up * 100),
        "net": int(net_amount * 100),
        "taxes": taxes_list,
        "total": int(total * 100)
    }
