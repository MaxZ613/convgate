from fractions import Fraction
from math import gcd

def solve(data):
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = sorted(data["cuts"])
    
    n_items = len(items)
    
    # scale order
    scale_order = []
    scale_items = {}  # scale -> list of (index, reversed)
    for idx, it in enumerate(items):
        s = it["scale"]
        if s not in scale_items:
            scale_items[s] = []
            scale_order.append(s)
        scale_items[s].append((idx, it["reversed"]))
    
    # select best sheet per person
    best_sheet = {}  # person -> (valid_count, sheet_index_in_list, sheet)
    for i, sh in enumerate(sheets):
        person = sh["person"]
        answers = sh["answers"]
        valid_count = 0
        for idx in range(n_items):
            a = answers[idx] if idx < len(answers) else None
            if a is not None and lowest <= a <= highest:
                valid_count += 1
        if person not in best_sheet:
            best_sheet[person] = (valid_count, i, sh)
        else:
            cur_count, cur_i, cur_sh = best_sheet[person]
            if valid_count >= cur_count:
                best_sheet[person] = (valid_count, i, sh)
    
    # order of people: order in which the sheets used stand in `sheets`
    # i.e., order by the index i of the chosen sheet
    person_order = sorted(best_sheet.keys(), key=lambda p: best_sheet[p][1])
    
    def frac_to_json(f):
        f = Fraction(f)
        return [f.numerator, f.denominator]
    
    people_results = []
    # for stats: scale -> list of exact scores (Fraction) for non-flat people with a score
    scale_scores = {s: [] for s in scale_order}
    
    for person in person_order:
        valid_count, idx_in_list, sh = best_sheet[person]
        answers = sh["answers"]
        
        # determine flat
        is_flat = False
        if valid_count >= flat_from:
            valid_vals = set()
            all_same = True
            first_val = None
            count_valid = 0
            for idx in range(n_items):
                a = answers[idx] if idx < len(answers) else None
                if a is not None and lowest <= a <= highest:
                    count_valid += 1
                    if first_val is None:
                        first_val = a
                    elif a != first_val:
                        all_same = False
            if count_valid >= flat_from and all_same:
                is_flat = True
        
        scores_list = []
        for s in scale_order:
            item_list = scale_items[s]
            valid_scores = []
            missing_count = 0
            for idx, rev in item_list:
                a = answers[idx] if idx < len(answers) else None
                if a is not None and lowest <= a <= highest:
                    if rev:
                        val = lowest + highest - a
                    else:
                        val = a
                    valid_scores.append(val)
                else:
                    missing_count += 1
            
            n_valid = len(valid_scores)
            n_total = len(item_list)
            
            if missing_count <= max_missing and n_valid >= 1:
                sum_valid = sum(valid_scores)
                mean_valid = Fraction(sum_valid, n_valid)
                exact_score = Fraction(sum_valid) + mean_valid * missing_count
                exact_score = Fraction(exact_score)
                # round half up
                # exact_score could be negative? scores are non-negative generally but let's handle half up properly
                num = exact_score.numerator
                den = exact_score.denominator
                # floor division with half up rounding
                # score_rounded = floor(exact_score + 1/2)
                half_added = exact_score + Fraction(1, 2)
                # floor division
                q = half_added.numerator // half_added.denominator
                score_rounded = q
                
                band = 0
                for c in cuts:
                    if c < score_rounded:
                        band += 1
                
                scores_list.append({"score": score_rounded, "band": band})
                
                if not is_flat:
                    scale_scores[s].append(exact_score)
            else:
                scores_list.append(None)
        
        people_results.append({
            "person": person,
            "flat": is_flat,
            "scores": scores_list
        })
    
    scales_results = []
    for s in scale_order:
        vals = scale_scores[s]
        n = len(vals)
        if n == 0:
            mean_json = None
            var_json = None
        else:
            mean_val = sum(vals, Fraction(0)) / n
            if n == 1:
                var_json = None
            else:
                ss = sum((v - mean_val) ** 2 for v in vals)
                var_val = ss / (n - 1)
                var_json = frac_to_json(var_val)
            mean_json = frac_to_json(mean_val)
        
        scales_results.append({
            "scale": s,
            "n": n,
            "mean": mean_json,
            "variance": var_json
        })
    
    return {
        "people": people_results,
        "scales": scales_results
    }
