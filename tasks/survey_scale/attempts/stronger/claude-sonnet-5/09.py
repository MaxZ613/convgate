from fractions import Fraction
import math

def solve(data):
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = data["cuts"]
    
    # scales in order of first appearance
    scale_order = []
    scale_items = {}  # scale -> list of (index, reversed)
    for idx, it in enumerate(items):
        s = it["scale"]
        if s not in scale_items:
            scale_items[s] = []
            scale_order.append(s)
        scale_items[s].append((idx, it["reversed"]))
    
    n_items = len(items)
    
    # pick best sheet per person
    # iterate sheets in order, for each person track best (count, index in sheets)
    best = {}  # person -> (count, idx, sheet)
    for i, sh in enumerate(sheets):
        person = sh["person"]
        answers = sh["answers"]
        count = 0
        for a in answers:
            if a is not None and lowest <= a <= highest:
                count += 1
        if person not in best:
            best[person] = (count, i, sh)
        else:
            bc, bi, bs = best[person]
            if count >= bc:
                best[person] = (count, i, sh)
    
    # order of people: order in which the sheets that are used stand in sheets
    # i.e. order by the index i of the chosen sheet
    person_list = sorted(best.keys(), key=lambda p: best[p][1])
    
    def is_valid(a):
        return a is not None and lowest <= a <= highest
    
    def item_score(a, reversed_):
        if reversed_:
            return lowest + highest - a
        return a
    
    people_results = []
    # scale_exact_scores[scale] = list of (exact_score Fraction) for non-flat people who have a score
    scale_scores_for_stats = {s: [] for s in scale_order}
    
    for person in person_list:
        count, idx, sh = best[person]
        answers = sh["answers"]
        
        # flat check
        flat = False
        if count >= flat_from:
            valid_vals = [a for a in answers if is_valid(a)]
            if len(valid_vals) >= flat_from:
                # all valid answers same number, before reversing
                # "they are all the same number as given" - means all valid answers equal
                first = valid_vals[0]
                if all(v == first for v in valid_vals):
                    flat = True
        
        scores_list = []
        for s in scale_order:
            idx_rev = scale_items[s]
            total_items = len(idx_rev)
            valid_item_scores = []
            missing_count = 0
            for (i2, rev) in idx_rev:
                a = answers[i2] if i2 < len(answers) else None
                if is_valid(a):
                    valid_item_scores.append(item_score(a, rev))
                else:
                    missing_count += 1
            
            if missing_count <= max_missing and len(valid_item_scores) >= 1:
                mean_valid = Fraction(sum(valid_item_scores), len(valid_item_scores))
                exact_score = Fraction(0)
                for (i2, rev) in idx_rev:
                    a = answers[i2] if i2 < len(answers) else None
                    if is_valid(a):
                        exact_score += item_score(a, rev)
                    else:
                        exact_score += mean_valid
                
                # round half up
                # exact_score is a Fraction
                floor_val = exact_score.numerator // exact_score.denominator
                frac_part = exact_score - floor_val
                if frac_part * 2 >= 1:
                    rounded = floor_val + 1
                else:
                    rounded = floor_val
                
                # band: number of cuts below the score shown
                band = sum(1 for c in cuts if c < rounded)
                
                scores_list.append({"score": rounded, "band": band})
                
                if not flat:
                    scale_scores_for_stats[s].append(exact_score)
            else:
                scores_list.append(None)
        
        people_results.append({
            "person": person,
            "flat": flat,
            "scores": scores_list
        })
    
    # compute stats
    scales_result = []
    for s in scale_order:
        vals = scale_scores_for_stats[s]
        n = len(vals)
        if n == 0:
            mean_frac = None
            var_frac = None
        else:
            total = sum(vals, Fraction(0))
            mean_frac = total / n
            if n == 1:
                var_frac = None
            else:
                ss = Fraction(0)
                for v in vals:
                    diff = v - mean_frac
                    ss += diff * diff
                var_frac = ss / (n - 1)
        
        def frac_to_list(f):
            if f is None:
                return None
            fr = Fraction(f)
            return [fr.numerator, fr.denominator]
        
        scales_result.append({
            "scale": s,
            "n": n,
            "mean": frac_to_list(mean_frac),
            "variance": frac_to_list(var_frac)
        })
    
    return {
        "people": people_results,
        "scales": scales_result
    }
