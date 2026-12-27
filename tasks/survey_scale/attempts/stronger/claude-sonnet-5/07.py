from fractions import Fraction
from collections import OrderedDict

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
    scale_item_idx = {}
    for i, it in enumerate(items):
        s = it["scale"]
        if s not in scale_item_idx:
            scale_item_idx[s] = []
            scale_order.append(s)
        scale_item_idx[s].append(i)
    
    # pick best sheet per person
    best = OrderedDict()  # person -> (idx_in_sheets, sheet)
    for idx, sh in enumerate(sheets):
        person = sh["person"]
        answers = sh["answers"]
        valid_count = 0
        for i in range(n_items):
            a = answers[i] if i < len(answers) else None
            if a is not None and lowest <= a <= highest:
                valid_count += 1
        if person not in best:
            best[person] = (valid_count, idx, sh)
        else:
            cur_count, cur_idx, cur_sh = best[person]
            if valid_count >= cur_count:
                best[person] = (valid_count, idx, sh)
    
    # order of people: order in which the sheets that are used stand in sheets
    # i.e. order by the idx of the used sheet
    people_list = sorted(best.items(), key=lambda kv: kv[1][1])
    
    results_people = []
    scale_scores = {s: [] for s in scale_order}  # list of exact scores (Fraction) for stats, excluding flat
    
    for person, (valid_count, idx, sh) in people_list:
        answers = sh["answers"]
        # pad answers if shorter than n_items
        full_answers = [answers[i] if i < len(answers) else None for i in range(n_items)]
        
        # determine validity and item scores
        item_valid = [False]*n_items
        item_score = [None]*n_items
        for i, it in enumerate(items):
            a = full_answers[i]
            if a is not None and lowest <= a <= highest:
                item_valid[i] = True
                if it["reversed"]:
                    item_score[i] = lowest + highest - a
                else:
                    item_score[i] = a
        
        # flat check: at least flat_from valid answers and all same number (raw answer, before reversing)
        valid_raw_answers = [full_answers[i] for i in range(n_items) if item_valid[i]]
        is_flat = False
        if len(valid_raw_answers) >= flat_from:
            if len(set(valid_raw_answers)) == 1:
                is_flat = True
        
        scores_out = []
        for s in scale_order:
            idxs = scale_item_idx[s]
            total_items = len(idxs)
            valid_idxs = [i for i in idxs if item_valid[i]]
            missing_count = total_items - len(valid_idxs)
            
            if missing_count <= max_missing and len(valid_idxs) >= 1:
                valid_scores = [item_score[i] for i in valid_idxs]
                sum_valid = sum(valid_scores)  # int
                mean_valid = Fraction(sum_valid, len(valid_idxs))
                
                exact_score = Fraction(sum_valid) + mean_valid * missing_count
                
                # round to nearest whole, half rounds up
                # exact_score is a Fraction
                num = exact_score.numerator
                den = exact_score.denominator
                # compute floor division with rounding half up
                # score = floor(exact_score + 1/2)
                shifted = exact_score + Fraction(1, 2)
                score_int = shifted.numerator // shifted.denominator
                # handle negative numbers properly - floor division in python works correctly for negatives
                
                band = 0
                for c in cuts:
                    if c < score_int:
                        band += 1
                
                scores_out.append({"score": score_int, "band": band})
                
                if not is_flat:
                    scale_scores[s].append(exact_score)
            else:
                scores_out.append(None)
        
        results_people.append({
            "person": person,
            "flat": is_flat,
            "scores": scores_out
        })
    
    # compute stats
    scales_out = []
    for s in scale_order:
        vals = scale_scores[s]
        n = len(vals)
        if n == 0:
            mean_frac = None
            var_frac = None
        else:
            total = sum(vals)
            mean_frac = Fraction(total, n)
            if n == 1:
                var_frac = None
            else:
                ss = sum((v - mean_frac)**2 for v in vals)
                var_frac = ss / (n - 1)
        
        def frac_to_list(f):
            if f is None:
                return None
            return [f.numerator, f.denominator]
        
        scales_out.append({
            "scale": s,
            "n": n,
            "mean": frac_to_list(mean_frac),
            "variance": frac_to_list(var_frac)
        })
    
    return {
        "people": results_people,
        "scales": scales_out
    }
