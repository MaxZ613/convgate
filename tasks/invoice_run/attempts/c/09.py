from decimal import Decimal, ROUND_HALF_EVEN, ROUND_UP, ROUND_DOWN
from datetime import datetime
from collections import defaultdict

def solve(data):
    customers = {c["id"]: c for c in data["customers"]}
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]
    
    processed_invoices = []
    for invoice in invoices:
        result = process_invoice(invoice, customers, tiers, tax_rates, minimum)
        processed_invoices.append((invoice["customer"], invoice["issued"], result))
    
    by_customer = defaultdict(list)
    for customer_id, issued, result in processed_invoices:
        by_customer[customer_id].append((issued, result))
    
    output = []
    for customer in data["customers"]:
        customer_id = customer["id"]
        if customer_id in by_customer:
            invoices_list = by_customer[customer_id]
            invoices_list.sort(key=lambda x: datetime.strptime(x[0], "%Y-%m-%d"), reverse=True)
            for _, result in invoices_list:
                output.append(result)
    
    return output

def process_invoice(invoice, customers, tiers, tax_rates, minimum):
    customer_discount_bp = customers[invoice["customer"]]["discount"]
    
    volumes = defaultdict(int)
    for line in invoice["lines"]:
        if line["quantity"] > 0:
            volumes[line["product"]] += line["quantity"]
    
    product_discounts = {}
    for product, volume in volumes.items():
        for tier in tiers:
            if tier["up_to"] is None or volume <= tier["up_to"]:
                product_discounts[product] = tier["discount"]
                break
    
    lines_by_tax_class = defaultdict(list)
    has_non_credit = False
    
    for line in invoice["lines"]:
        gross = Decimal(line["quantity"] * line["unit_price"])
        
        if line["quantity"] > 0:
            volume_discount_bp = product_discounts.get(line["product"], 0)
            has_non_credit = True
        else:
            volume_discount_bp = 0
        
        volume_discount = round_half_even(gross * Decimal(volume_discount_bp) / Decimal(10000))
        
        after_volume = gross - volume_discount
        customer_discount = round_half_even(after_volume * Decimal(customer_discount_bp) / Decimal(10000))
        
        net = gross - volume_discount - customer_discount
        
        lines_by_tax_class[line["tax_class"]].append(net)
    
    subtotal = sum(sum(amounts) for amounts in lines_by_tax_class.values())
    
    top_up = Decimal(0)
    if has_non_credit and subtotal < minimum["amount"]:
        top_up = Decimal(minimum["amount"]) - subtotal
        lines_by_tax_class[minimum["tax_class"]].append(top_up)
    
    net_total = subtotal + top_up
    taxes_dict = {}
    
    for tax_class in lines_by_tax_class:
        taxable = sum(lines_by_tax_class[tax_class])
        tax_rate = tax_rates[tax_class]
        tax = round_half_away_from_zero(taxable * Decimal(tax_rate) / Decimal(10000))
        taxes_dict[tax_class] = tax
    
    tax_classes_sorted = sorted(taxes_dict.keys())
    taxes_list = [[tc, int(taxes_dict[tc])] for tc in tax_classes_sorted]
    
    total = net_total + sum(taxes_dict.values())
    
    return {
        "id": invoice["id"],
        "top_up": int(top_up),
        "net": int(net_total),
        "taxes": taxes_list,
        "total": int(total)
    }

def round_half_even(d):
    return d.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN)

def round_half_away_from_zero(d):
    sign = 1 if d >= 0 else -1
    abs_d = abs(d)
    frac = abs_d % 1
    
    if frac == Decimal('0.5'):
        return Decimal(int(abs_d) + 1) * sign
    else:
        return int(abs_d.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN)) * sign
