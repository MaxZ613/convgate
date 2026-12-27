def solve(data):
    from math import gcd
    from fractions import Fraction
    
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = data["cuts"]
    
    # Get scales in order of first appearance
    scales_order = []
    scales_seen = set()
    for item in items:
        s = item["scale"]
        if s not in scales_seen:
            scales_order.append(s)
            scales_seen.add(s)
    
    # Items per scale (indices)
    scale_items = {s: [] for s in scales_order}
    for idx, item in enumerate(items):
        scale_items[item["scale"]].append(idx)
    
    # For each person, find their best sheet
    # "best" = most valid answers; ties -> last in sheets
    person_best = {}  # person -> (valid_count, sheet_index, sheet)
    for sheet_idx, sheet in enumerate(sheets):
        person = sheet["person"]
        answers = sheet["answers"]
        # Count valid answers
        valid_count = 0
        for ans in answers:
            if ans is not None and lowest <= ans <= highest:
                valid_count += 1
        if person not in person_best:
            person_best[person] = (valid_count, sheet_idx, sheet)
        else:
            prev_valid, prev_idx, prev_sheet = person_best[person]
            if valid_count >= prev_valid:  # last one wins on tie
                person_best[person] = (valid_count, sheet_idx, sheet)
    
    # Order of people = order of their chosen sheets in sheets list
    # We need to output people in order of their used sheet's position in sheets
    used_sheet_indices = {}  # person -> sheet_idx
    for person, (vc, sidx, sheet) in person_best.items():
        used_sheet_indices[person] = sidx
    
    people_order = sorted(person_best.keys(), key=lambda p: used_sheet_indices[p])
    
    # Process each person
    def make_fraction(num, den):
        if num == 0:
            return [0, 1]
        g = gcd(abs(num), abs(den))
        n, d = num // g, den // g
        if d < 0:
            n, d = -n, -d
        return [n, d]
    
    people_results = []
    # scale -> list of exact scores (as Fraction) for non-flat people
    scale_exact_scores = {s: [] for s in scales_order}
    
    for person in people_order:
        vc, sidx, sheet = person_best[person]
        answers = sheet["answers"]
        
        # Determine flat: at least flat_from valid answers, all same (before reversing)
        valid_raw = [ans for ans in answers if ans is not None and lowest <= ans <= highest]
        is_flat = False
        if len(valid_raw) >= flat_from and len(set(valid_raw)) == 1:
            is_flat = True
        
        # Compute scores per scale
        scores_list = []
        person_scale_scores = {}  # scale -> (exact_score as Fraction, score_int, band)
        
        for s in scales_order:
            idxs = scale_items[s]
            # Get item scores for valid answers
            valid_item_scores = []
            missing_count = 0
            for i in idxs:
                ans = answers[i]
                if ans is None or not (lowest <= ans <= highest):
                    missing_count += 1
                else:
                    item_score = ans
                    if items[i]["reversed"]:
                        item_score = lowest + highest - ans
                    valid_item_scores.append(item_score)
            
            if missing_count > max_missing or len(valid_item_scores) == 0:
                scores_list.append(None)
                continue
            
            # Mean of valid item scores
            valid_sum = sum(valid_item_scores)
            valid_n = len(valid_item_scores)
            mean_valid = Fraction(valid_sum, valid_n)
            
            # Exact score = sum of valid + missing * mean
            exact_score = Fraction(valid_sum) + Fraction(missing_count) * mean_valid
            # = valid_sum + missing_count * valid_sum / valid_n
            # = valid_sum * (1 + missing_count/valid_n)
            # = valid_sum * (valid_n + missing_count) / valid_n
            
            # Round to integer with half-up
            # half-up: floor(x + 0.5)
            import math
            score_half = exact_score + Fraction(1, 2)
            score_int = math.floor(score_half)
            
            # Band = number of cuts strictly below score_int
            band = sum(1 for c in cuts if c < score_int)
            
            scores_list.append({"score": score_int, "band": band})
            person_scale_scores[s] = exact_score
        
        people_results.append({
            "person": person,
            "flat": is_flat,
            "scores": scores_list,
            "scale_scores": person_scale_scores
        })
        
        if not is_flat:
            for s in scales_order:
                if s in person_scale_scores:
                    scale_exact_scores[s].append(person_scale_scores[s])
    
    # Compute statistics per scale
    scales_results = []
    for s in scales_order:
        ex_scores = scale_exact_scores[s]
        n = len(ex_scores)
        if n == 0:
            mean_out = None
            var_out = None
        else:
            mean_frac = sum(ex_scores, Fraction(0)) / n
            mean_num = mean_frac.numerator
            mean_den = mean_frac.denominator
            mean_out = make_fraction(mean_num, mean_den)
            
            if n == 1:
                var_out = None
            else:
                var_frac = sum((x - mean_frac)**2 for x in ex_scores) / (n - 1)
                var_num = var_frac.numerator
                var_den = var_frac.denominator
                var_out = make_fraction(var_num, var_den)
        
        scales_results.append({
            "scale": s,
            "n": n,
            "mean": mean_out,
            "variance": var_out
        })
    
    # Build final output
    output_people = []
    for pr in people_results:
        output_people.append({
            "person": pr["person"],
            "flat": pr["flat"],
            "scores": pr["scores"]
        })
    
    return {"people": output_people, "scales": scales_results}
