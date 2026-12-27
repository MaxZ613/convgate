def solve(data):
    import decimal
    
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]
    
    customer_map = {c["id"]: c for c in customers}
    customer_order = {c["id"]: i for i, c in enumerate(customers)}
    inv_orig_order = {inv["id"]: i for i, inv in enumerate(invoices)}
    
    def find_tier_discount(volume):
        for tier in tiers:
            if tier["up_to"] is None:
                return tier["discount"]
            if volume <= tier["up_to"]:
                return tier["discount"]
        return tiers[-1]["discount"]
    
    D = decimal.Decimal
    
    def round_half_even(x):
        return int(x.quantize(D('1'), rounding=decimal.ROUND_HALF_EVEN))
    
    def round_half_away(x):
        if x >= 0:
            return int(x.quantize(D('1'), rounding=decimal.ROUND_HALF_UP))
        else:
            return int(x.quantize(D('1'), rounding=decimal.ROUND_HALF_DOWN))
    
    results = []
    
    for inv in invoices:
        customer_id = inv["customer"]
        customer = customer_map[customer_id]
        cust_discount_bp = customer["discount"]
        lines = inv["lines"]
        
        # Volume per product (positive quantities only)
        product_volume = {}
        for line in lines:
            qty = line["quantity"]
            if qty > 0:
                prod = line["product"]
                product_volume[prod] = product_volume.get(prod, 0) + qty
        
        tax_classes_seen = set()
        line_net_by_tax = {}
        
        for line in lines:
            qty = line["quantity"]
            unit_price = line["unit_price"]
            tax_class = line["tax_class"]
            prod = line["product"]
            
            tax_classes_seen.add(tax_class)
            gross = qty * unit_price
            is_credit = qty < 0
            
            if is_credit:
                vol_discount = 0
                after_vol = gross
            else:
                volume = product_volume.get(prod, 0)
                tier_discount_bp = find_tier_discount(volume)
                vol_discount_raw = D(gross) * D(tier_discount_bp) / D(10000)
                vol_discount = round_half_even(vol_discount_raw)
                after_vol = gross - vol_discount
            
            cust_discount_raw = D(after_vol) * D(cust_discount_bp) / D(10000)
            cust_discount = round_half_even(cust_discount_raw)
            
            net = gross - vol_discount - cust_discount
            line_net_by_tax[tax_class] = line_net_by_tax.get(tax_class, 0) + net
        
        subtotal = sum(line_net_by_tax.values())
        
        min_amount = minimum["amount"]
        min_tax_class = minimum["tax_class"]
        all_credit = all(line["quantity"] < 0 for line in lines)
        
        if not all_credit and subtotal < min_amount:
            top_up = min_amount - subtotal
        else:
            top_up = 0
        
        net_total = subtotal + top_up
        
        taxable = dict(line_net_by_tax)
        if top_up > 0:
            tax_classes_seen.add(min_tax_class)
            taxable[min_tax_class] = taxable.get(min_tax_class, 0) + top_up
        
        taxes = []
        for tc in sorted(tax_classes_seen):
            taxable_amt = taxable.get(tc, 0)
            rate = tax_rates[tc]
            tax_raw = D(taxable_amt) * D(rate) / D(10000)
            tax = round_half_away(tax_raw)
            taxes.append([tc, tax])
        
        total_tax = sum(t for _, t in taxes)
        total = net_total + total_tax
        
        results.append({
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total,
            "_customer": customer_id,
            "_issued": inv["issued"],
            "_orig_order": inv_orig_order[inv["id"]],
        })
    
    results.sort(key=lambda r: (
        customer_order[r["_customer"]],
        tuple(-int(x) for x in r["_issued"].split("-")),
        r["_orig_order"]
    ))
    
    return [
        {"id": r["id"], "top_up": r["top_up"], "net": r["net"], "taxes": r["taxes"], "total": r["total"]}
        for r in results
    ]
