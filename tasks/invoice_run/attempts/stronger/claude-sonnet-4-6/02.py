def solve(data):
    import decimal
    
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]
    
    customer_map = {c["id"]: c for c in customers}
    customer_order = {c["id"]: i for i, c in enumerate(customers)}
    inv_original_order = {inv["id"]: i for i, inv in enumerate(invoices)}
    inv_map = {inv["id"]: inv for inv in invoices}
    
    def find_tier_discount(volume):
        for tier in tiers:
            if tier["up_to"] is None or volume <= tier["up_to"]:
                return tier["discount"]
        return tiers[-1]["discount"]
    
    def round_even(numerator, denominator=10000):
        # Round half to even
        val = decimal.Decimal(numerator) / decimal.Decimal(denominator)
        return int(val.quantize(decimal.Decimal('1'), rounding=decimal.ROUND_HALF_EVEN))
    
    def round_away_from_zero(numerator, denominator=10000):
        # Round half away from zero
        val = decimal.Decimal(numerator) / decimal.Decimal(denominator)
        return int(val.quantize(decimal.Decimal('1'), rounding=decimal.ROUND_HALF_UP))
    
    # Note: decimal.ROUND_HALF_UP rounds toward +inf, not away from zero
    # For negative: -0.5 -> 0 with ROUND_HALF_UP, but we want -1
    # We need ROUND_05UP? No, we need a custom approach
    # Actually the correct rounding is: if exactly half, go away from zero
    # For positive: 0.5 -> 1 (ROUND_HALF_UP works)
    # For negative: -0.5 -> -1 (need ROUND_HALF_DOWN which goes toward -inf)
    # Solution: use abs, round, restore sign
    
    def round_away_from_zero2(numerator, denominator=10000):
        val = decimal.Decimal(numerator) / decimal.Decimal(denominator)
        # For negative values at exactly half, we need to go more negative
        if val < 0:
            return -int((-val).quantize(decimal.Decimal('1'), rounding=decimal.ROUND_HALF_UP))
        else:
            return int(val.quantize(decimal.Decimal('1'), rounding=decimal.ROUND_HALF_UP))
    
    results = []
    
    for inv in invoices:
        customer = customer_map[inv["customer"]]
        cust_discount = customer["discount"]
        lines = inv["lines"]
        
        # Compute product volumes (credit lines excluded)
        product_volumes = {}
        for line in lines:
            if line["quantity"] > 0:
                prod = line["product"]
                product_volumes[prod] = product_volumes.get(prod, 0) + line["quantity"]
        
        tax_class_nets = {}
        tax_classes_seen = set()
        subtotal = 0
        
        for line in lines:
            qty = line["quantity"]
            unit_price = line["unit_price"]
            tax_class = line["tax_class"]
            gross = qty * unit_price
            tax_classes_seen.add(tax_class)
            
            is_credit = qty < 0
            
            if not is_credit:
                vol = product_volumes.get(line["product"], 0)
                vol_discount_rate = find_tier_discount(vol)
                vol_discount = round_even(gross * vol_discount_rate)
            else:
                vol_discount = 0
            
            after_vol = gross - vol_discount
            cust_discount_amt = round_even(after_vol * cust_discount)
            
            net = gross - vol_discount - cust_discount_amt
            subtotal += net
            tax_class_nets[tax_class] = tax_class_nets.get(tax_class, 0) + net
        
        # Minimum charge top-up
        all_credit = all(line["quantity"] < 0 for line in lines)
        
        if not all_credit and subtotal < minimum["amount"]:
            top_up = minimum["amount"] - subtotal
        else:
            top_up = 0
        
        net_total = subtotal + top_up
        
        if top_up > 0:
            tc = minimum["tax_class"]
            tax_class_nets[tc] = tax_class_nets.get(tc, 0) + top_up
            tax_classes_seen.add(tc)
        
        # Compute taxes
        taxes = []
        for tc in sorted(tax_classes_seen):
            taxable = tax_class_nets.get(tc, 0)
            rate = tax_rates[tc]
            tax = round_away_from_zero2(taxable * rate)
            taxes.append([tc, tax])
        
        total_tax = sum(t for _, t in taxes)
        total = net_total + total_tax
        
        results.append({
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total
        })
    
    def sort_key(r):
        inv = inv_map[r["id"]]
        cust_idx = customer_order[inv["customer"]]
        date_parts = tuple(-int(x) for x in inv["issued"].split("-"))
        orig_idx = inv_original_order[r["id"]]
        return (cust_idx, date_parts, orig_idx)
    
    results.sort(key=sort_key)
    
    return results
