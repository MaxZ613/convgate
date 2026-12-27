def solve(data):
    from fractions import Fraction
    from math import gcd
    
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = data["cuts"]
    
    # Identify scales in order of first appearance
    scales_order = []
    scales_seen = set()
    for item in items:
        s = item["scale"]
        if s not in scales_seen:
            scales_order.append(s)
            scales_seen.add(s)
    
    # Group items by scale (indices)
    scale_items = {s: [] for s in scales_order}
    for idx, item in enumerate(items):
        scale_items[item["scale"]].append(idx)
    
    # For each person, find best sheet
    # "best" = most valid answers, last in sheets if tie
    person_best = {}  # person -> (valid_count, sheet_index, sheet)
    for sheet_idx, sheet in enumerate(sheets):
        person = sheet["person"]
        answers = sheet["answers"]
        valid_count = sum(1 for a in answers if a is not None and lowest <= a <= highest)
        if person not in person_best:
            person_best[person] = (valid_count, sheet_idx, sheet)
        else:
            prev_valid, prev_idx, prev_sheet = person_best[person]
            if valid_count >= prev_valid:
                person_best[person] = (valid_count, sheet_idx, sheet)
    
    # Order people by sheet_idx (order in which their used sheets appear)
    people_ordered = sorted(person_best.values(), key=lambda x: x[1])
    
    def is_flat(answers):
        valid = [a for a in answers if a is not None and lowest <= a <= highest]
        if len(valid) < flat_from:
            return False
        return len(set(valid)) == 1
    
    def to_fraction(num, den):
        if num == 0:
            return [0, 1]
        g = gcd(abs(num), abs(den))
        n, d = num // g, den // g
        if d < 0:
            n, d = -n, -d
        return [n, d]
    
    result_people = []
    # scale -> list of exact scores (Fraction) for non-flat people
    scale_scores = {s: [] for s in scales_order}
    
    for valid_count, sheet_idx, sheet in people_ordered:
        person = sheet["person"]
        answers = sheet["answers"]
        flat = is_flat(answers)
        
        person_scores = []
        for scale in scales_order:
            idxs = scale_items[scale]
            # Get item scores for this scale
            item_answers = []
            for i in idxs:
                a = answers[i]
                if a is not None and lowest <= a <= highest:
                    # valid
                    if items[i]["reversed"]:
                        item_answers.append((i, lowest + highest - a, True))
                    else:
                        item_answers.append((i, a, True))
                else:
                    item_answers.append((i, None, False))
            
            valid_items = [(i, v) for i, v, ok in item_answers if ok]
            missing_count = len(idxs) - len(valid_items)
            
            if missing_count > max_missing or len(valid_items) == 0:
                person_scores.append(None)
                continue
            
            # Exact score using fractions
            valid_sum = sum(v for _, v in valid_items)
            n_valid = len(valid_items)
            # mean of valid = valid_sum / n_valid
            # each missing replaced by mean
            # total = valid_sum + missing_count * (valid_sum / n_valid)
            # = valid_sum * (1 + missing_count / n_valid)
            # = valid_sum * (n_valid + missing_count) / n_valid
            n_total = len(idxs)
            exact = Fraction(valid_sum * n_total, n_valid)
            
            # Round to nearest integer, half up
            floored = int(exact)
            frac_part = exact - floored
            if frac_part > Fraction(1, 2) or frac_part == Fraction(1, 2):
                score_shown = floored + 1
            else:
                score_shown = floored
            
            band = sum(1 for c in cuts if c < score_shown)
            person_scores.append({"score": score_shown, "band": band})
            
            if not flat:
                scale_scores[scale].append(exact)
        
        result_people.append({"person": person, "flat": flat, "scores": person_scores})
    
    result_scales = []
    for scale in scales_order:
        scores = scale_scores[scale]
        n = len(scores)
        if n == 0:
            mean_out = None
            var_out = None
        else:
            mean_exact = sum(scores, Fraction(0)) / n
            mean_num, mean_den = mean_exact.numerator, mean_exact.denominator
            mean_out = to_fraction(mean_num, mean_den)
            if n == 1:
                var_out = None
            else:
                var_exact = sum((s - mean_exact)**2 for s in scores) / (n - 1)
                var_out = to_fraction(var_exact.numerator, var_exact.denominator)
        result_scales.append({"scale": scale, "n": n, "mean": mean_out, "variance": var_out})
    
    return {"people": result_people, "scales": result_scales}
