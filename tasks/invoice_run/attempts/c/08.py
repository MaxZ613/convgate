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
        processed_invoices.append(result)
    
    # Group by customer and sort
    customer_invoices = {}
    for inv in processed_invoices:
        customer_id = inv["customer_id"]
        if customer_id not in customer_invoices:
            customer_invoices[customer_id] = []
        customer_invoices[customer_id].append(inv)
    
    # Sort each customer's invoices: by date (newest first), then by original order
    for customer_id in customer_invoices:
        customer_invoices[customer_id].sort(
            key=lambda x: (-datetime.strptime(x["issued"], "%Y-%m-%d").timestamp(), x["order"])
        )
    
    # Build output in customer order
    output = []
    for customer in data["customers"]:
        if customer["id"] in customer_invoices:
            for inv in customer_invoices[customer["id"]]:
                output.append({
                    "id": inv["id"],
                    "top_up": inv["top_up"],
                    "net": inv["net"],
                    "taxes": inv["taxes"],
                    "total": inv["total"]
                })
    
    return output

def process_invoice(invoice, customers, tiers, tax_rates, minimum):
    invoice_id = invoice["id"]
    customer_id = invoice["customer"]
    issued = invoice["issued"]
    lines = invoice["lines"]
    
    customer_discount = Decimal(customers[customer_id]["discount"])
    
    # Calculate volume discounts per product
    volumes = {}
    for line in lines:
        product = line["product"]
        quantity = line["quantity"]
        if quantity > 0:  # Credit lines not included
            volumes[product] = volumes.get(product, 0) + quantity
    
    # Process each line
    line_results = []
    has_non_credit = False
    
    for line in lines:
        product = line["product"]
        quantity = line["quantity"]
        unit_price = Decimal(line["unit_price"])
        tax_class = line["tax_class"]
        
        gross = quantity * unit_price
        is_credit = quantity < 0
        
        if not is_credit:
            has_non_credit = True
        
        # Volume discount
        volume_discount = Decimal(0)
        if not is_credit:
            volume = volumes[product]
            tier = get_tier(volume, tiers)
            volume_discount_rate = Decimal(tier["discount"])
            volume_discount = (Decimal(gross) * volume_discount_rate / Decimal(10000)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_EVEN
            )
        
        # Customer discount
        after_volume = Decimal(gross) - volume_discount
        customer_discount_amount = (after_volume * customer_discount / Decimal(10000)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_EVEN
        )
        
        net_line = Decimal(gross) - volume_discount - customer_discount_amount
        
        line_results.append({
            "net": net_line,
            "tax_class": tax_class,
            "is_credit": is_credit
        })
    
    # Calculate subtotal
    subtotal = sum(lr["net"] for lr in line_results)
    
    # Minimum charge
    top_up = Decimal(0)
    if has_non_credit and subtotal < Decimal(minimum["amount"]):
        top_up = Decimal(minimum["amount"]) - subtotal
    
    net_total = subtotal + top_up
    
    # Collect tax classes
    tax_classes_in_invoice = set(lr["tax_class"] for lr in line_results)
    if top_up > 0:
        tax_classes_in_invoice.add(minimum["tax_class"])
    
    # Calculate taxes
    taxes_dict = {}
    for tax_class in tax_classes_in_invoice:
        taxable = Decimal(0)
        
        # Sum net amounts for this tax class
        for lr in line_results:
            if lr["tax_class"] == tax_class:
                taxable += lr["net"]
        
        # Add top-up if applicable
        if top_up > 0 and tax_class == minimum["tax_class"]:
            taxable += top_up
        
        # Calculate tax
        tax_rate = Decimal(tax_rates[tax_class])
        tax_amount = (taxable * tax_rate / Decimal(10000)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        taxes_dict[tax_class] = tax_amount
    
    # Sort tax classes
    sorted_tax_classes = sorted(taxes_dict.keys(), key=lambda x: (x.isalpha(), x))
    taxes = [[tc, int(taxes_dict[tc] * 100)] for tc in sorted_tax_classes]
    
    total = int(net_total * 100) + sum(t[1] for t in taxes)
    
    return {
        "id": invoice_id,
        "customer_id": customer_id,
        "issued": issued,
        "order": invoices.index(invoice) if isinstance(invoices, list) else 0,
        "top_up": int(top_up * 100),
        "net": int(net_total * 100),
        "taxes": taxes,
        "total": total
    }

def get_tier(volume, tiers):
    for i, tier in enumerate(tiers):
        if tier["up_to"] is None or volume <= tier["up_to"]:
            return tier
    return tiers[-1]

# Store original invoice list to access via index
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
    customer_invoices = {}
    for inv in processed_invoices:
        customer_id = inv["customer_id"]
        if customer_id not in customer_invoices:
            customer_invoices[customer_id] = []
        customer_invoices[customer_id].append(inv)
    
    # Sort each customer's invoices: by date (newest first), then by original order
    for customer_id in customer_invoices:
        customer_invoices[customer_id].sort(
            key=lambda x: (-datetime.strptime(x["issued"], "%Y-%m-%d").timestamp(), x["order"])
        )
    
    # Build output in customer order
    output = []
    for customer in data["customers"]:
        if customer["id"] in customer_invoices:
            for inv in customer_invoices[customer["id"]]:
                output.append({
                    "id": inv["id"],
                    "top_up": inv["top_up"],
                    "net": inv["net"],
                    "taxes": inv["taxes"],
                    "total": inv["total"]
                })
    
    return output

def process_invoice(invoice, customers, tiers, tax_rates, minimum, order_idx):
    invoice_id = invoice["id"]
    customer_id = invoice["customer"]
    issued = invoice["issued"]
    lines = invoice["lines"]
    
    customer_discount = Decimal(customers[customer_id]["discount"])
    
    # Calculate volume discounts per product
    volumes = {}
    for line in lines:
        product = line["product"]
        quantity = line["quantity"]
        if quantity > 0:  # Credit lines not included
            volumes[product] = volumes.get(product, 0) + quantity
    
    # Process each line
    line_results = []
    has_non_credit = False
    
    for line in lines:
        product = line["product"]
        quantity = line["quantity"]
        unit_price = Decimal(line["unit_price"])
        tax_class = line["tax_class"]
        
        gross = Decimal(quantity) * unit_price
        is_credit = quantity < 0
        
        if not is_credit:
            has_non_credit = True
        
        # Volume discount
        volume_discount = Decimal(0)
        if not is_credit:
            volume = volumes[product]
            tier = get_tier(volume, tiers)
            volume_discount_rate = Decimal(tier["discount"])
            volume_discount = (gross * volume_discount_rate / Decimal(10000)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_EVEN
            )
        
        # Customer discount
        after_volume = gross - volume_discount
        customer_discount_amount = (after_volume * customer_discount / Decimal(10000)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_EVEN
        )
        
        net_line = gross - volume_discount - customer_discount_amount
        
        line_results.append({
            "net": net_line,
            "tax_class": tax_class,
            "is_credit": is_credit
        })
    
    # Calculate subtotal
    subtotal = sum(lr["net"] for lr in line_results)
    
    # Minimum charge
    top_up = Decimal(0)
    if has_non_credit and subtotal < Decimal(minimum["amount"]):
        top_up = Decimal(minimum["amount"]) - subtotal
    
    net_total = subtotal + top_up
    
    # Collect tax classes
    tax_classes_in_invoice = set(lr["tax_class"] for lr in line_results)
    if top_up > 0:
        tax_classes_in_invoice.add(minimum["tax_class"])
    
    # Calculate taxes
    taxes_dict = {}
    for tax_class in tax_classes_in_invoice:
        taxable = Decimal(0)
        
        # Sum net amounts for this tax class
        for lr in line_results:
            if lr["tax_class"] == tax_class:
                taxable += lr["net"]
        
        # Add top-up if applicable
        if top_up > 0 and tax_class == minimum["tax_class"]:
            taxable += top_up
        
        # Calculate tax
        tax_rate = Decimal(tax_rates[tax_class])
        tax_amount = (taxable * tax_rate / Decimal(10000)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        taxes_dict[tax_class] = tax_amount
    
    # Sort tax classes
    sorted_tax_classes = sorted(taxes_dict.keys(), key=lambda x: (x.isalpha(), x))
    taxes = [[tc, int(taxes_dict[tc] * 100)] for tc in sorted_tax_classes]
    
    total = int(net_total * 100) + sum(t[1] for t in taxes)
    
    return {
        "id": invoice_id,
        "customer_id": customer_id,
        "issued": issued,
        "order": order_idx,
        "top_up": int(top_up * 100),
        "net": int(net_total * 100),
        "taxes": taxes,
        "total": total
    }

def get_tier(volume, tiers):
    for tier in tiers:
        if tier["up_to"] is None or volume <= tier["up_to"]:
            return tier
    return tiers[-1]
