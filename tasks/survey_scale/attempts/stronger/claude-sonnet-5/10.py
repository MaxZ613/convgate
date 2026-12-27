from fractions import Fraction
from math import floor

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
    scale_items = {}  # scale -> list of item indices
    for idx, it in enumerate(items):
        sc = it["scale"]
        if sc not in scale_items:
            scale_items[sc] = []
            scale_order.append(sc)
        scale_items[sc].append(idx)
    
    # pick best sheet per person
    best_sheet_idx = {}  # person -> (index in sheets, valid_count)
    for i, sh in enumerate(sheets):
        person = sh["person"]
        answers = sh["answers"]
        valid_count = 0
        for a in answers:
            if a is not None and lowest <= a <= highest:
                valid_count += 1
        if person not in best_sheet_idx:
            best_sheet_idx[person] = (i, valid_count)
        else:
            cur_i, cur_count = best_sheet_idx[person]
            if valid_count >= cur_count:
                best_sheet_idx[person] = (i, valid_count)
    
    # order of people: order in which sheets used stand in sheets list
    # i.e., for each person, find the index of their used sheet, then order people by that index
    used_indices = sorted(best_sheet_idx.items(), key=lambda kv: kv[1][0])
    # kv = (person, (idx, count))
    people_order = [person for person, (idx, cnt) in used_indices]
    
    def round_half_up(x):
        # x is a Fraction
        # round to nearest integer, half rounds up
        floor_val = floor(x)
        diff = x - floor_val
        if diff > Fraction(1, 2):
            return floor_val + 1
        elif diff == Fraction(1, 2):
            return floor_val + 1
        else:
            return floor_val
    
    people_results = []
    # for stats: scale -> list of exact scores (Fraction) for non-flat people with score
    scale_scores_for_stats = {sc: [] for sc in scale_order}
    
    for person in people_order:
        idx, cnt = best_sheet_idx[person]
        sh = sheets[idx]
        answers = sh["answers"]
        
        # determine valid answers mask
        valid_mask = [a is not None and lowest <= a <= highest for a in answers]
        valid_count_total = sum(valid_mask)
        
        # flat check
        is_flat = False
        if valid_count_total >= flat_from:
            valid_vals = [answers[i] for i in range(n_items) if valid_mask[i]]
            if len(set(valid_vals)) == 1:
                is_flat = True
        
        scores_list = []
        for sc in scale_order:
            item_idxs = scale_items[sc]
            valid_scores = []
            missing_count = 0
            for i in item_idxs:
                if valid_mask[i]:
                    a = answers[i]
                    if items[i]["reversed"]:
                        s = lowest + highest - a
                    else:
                        s = a
                    valid_scores.append(s)
                else:
                    missing_count += 1
            
            n_valid = len(valid_scores)
            total_in_scale = len(item_idxs)
            
            if missing_count <= max_missing and n_valid >= 1:
                # compute exact score
                sum_valid = sum(valid_scores)
                mean_valid = Fraction(sum_valid, n_valid)
                exact_score = Fraction(sum_valid) + mean_valid * missing_count
                score_rounded = round_half_up(exact_score)
                
                scores_list.append((exact_score, score_rounded))
                
                if not is_flat:
                    scale_scores_for_stats[sc].append(exact_score)
            else:
                scores_list.append(None)
        
        people_results.append({
            "person": person,
            "flat": is_flat,
            "scores_raw": scores_list
        })
    
    # compute band for each score
    def compute_band(score_val):
        band = 0
        for c in cuts:
            if c < score_val:
                band += 1
        return band
    
    people_output = []
    for pr in people_results:
        scores_out = []
        for item in pr["scores_raw"]:
            if item is None:
                scores_out.append(None)
            else:
                exact_score, score_rounded = item
                band = compute_band(score_rounded)
                scores_out.append({"score": score_rounded, "band": band})
        people_output.append({
            "person": pr["person"],
            "flat": pr["flat"],
            "scores": scores_out
        })
    
    # compute scale stats
    scales_output = []
    for sc in scale_order:
        vals = scale_scores_for_stats[sc]
        n = len(vals)
        if n == 0:
            mean_frac = None
            var_frac = None
        else:
            total = sum(vals)
            mean_val = Fraction(total, n)
            if n == 1:
                var_frac = None
            else:
                ss = sum((v - mean_val) ** 2 for v in vals)
                var_val = ss / (n - 1)
                var_frac = [var_val.numerator, var_val.denominator]
            mean_frac = [mean_val.numerator, mean_val.denominator]
        
        scales_output.append({
            "scale": sc,
            "n": n,
            "mean": mean_frac,
            "variance": var_frac
        })
    
    return {
        "people": people_output,
        "scales": scales_output
    }
