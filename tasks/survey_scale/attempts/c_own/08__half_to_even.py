import json
from fractions import Fraction
from math import gcd
from collections import defaultdict, OrderedDict

def solve(data):
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = data["cuts"]
    
    # Group sheets by person, keep the one with most valid answers (last one if tie)
    person_sheets = defaultdict(list)
    for idx, sheet in enumerate(sheets):
        person_sheets[sheet["person"]].append((idx, sheet))
    
    selected_sheets = {}
    for person, sheet_list in person_sheets.items():
        best_idx, best_sheet = max(sheet_list, key=lambda x: (count_valid_answers(x[1]["answers"], lowest, highest), x[0]))
        selected_sheets[person] = (best_idx, best_sheet)
    
    # Identify scales in order of first appearance
    scale_order = []
    scale_set = set()
    for item in items:
        if item["scale"] not in scale_set:
            scale_order.append(item["scale"])
            scale_set.add(item["scale"])
    
    # Process each person
    people_results = []
    scale_scores = defaultdict(list)  # scale -> list of exact scores
    
    for person in sorted(selected_sheets.keys(), key=lambda p: selected_sheets[p][0]):
        idx, sheet = selected_sheets[person]
        answers = sheet["answers"]
        
        # Check if flat
        is_flat = check_flat(answers, lowest, highest, flat_from)
        
        # Calculate scores for each scale
        scores = []
        for scale in scale_order:
            score_data = calculate_score(scale, items, answers, lowest, highest, max_missing)
            if score_data is not None and not is_flat:
                scale_scores[scale].append(score_data["exact"])
            scores.append(score_data)
        
        people_results.append({
            "person": person,
            "flat": is_flat,
            "scores": scores
        })
    
    # Calculate statistics for each scale
    scales_results = []
    for scale in scale_order:
        scores_list = scale_scores[scale]
        n = len(scores_list)
        
        if n == 0:
            scales_results.append({
                "scale": scale,
                "n": 0,
                "mean": None,
                "variance": None
            })
        else:
            # Mean
            total = sum(scores_list)
            mean_frac = [total, n]
            mean_frac = reduce_fraction(mean_frac[0], mean_frac[1])
            
            # Variance
            if n == 1:
                variance = None
            else:
                mean_exact = total / n
                sum_sq_diff = sum((s - mean_exact) ** 2 for s in scores_list)
                # sum_sq_diff as fraction
                variance_num = int(sum_sq_diff * n * (n - 1))
                variance_den = n * (n - 1)
                # More precise: work with fractions
                sum_sq_diff_frac = [0, 1]
                for s in scores_list:
                    # (s - total/n)^2 = (s*n - total)^2 / n^2
                    diff_num = s * n - total
                    diff_sq_num = diff_num ** 2
                    diff_sq_den = n ** 2
                    sum_sq_diff_frac = add_fractions(sum_sq_diff_frac, [diff_sq_num, diff_sq_den])
                
                # variance = sum_sq_diff / (n - 1)
                variance = [sum_sq_diff_frac[0], sum_sq_diff_frac[1] * (n - 1)]
                variance = reduce_fraction(variance[0], variance[1])
            
            scales_results.append({
                "scale": scale,
                "n": n,
                "mean": mean_frac,
                "variance": variance
            })
    
    # Format output
    output_people = []
    for person_result in people_results:
        scores_output = []
        for score_data in person_result["scores"]:
            if score_data is None:
                scores_output.append(None)
            else:
                band = sum(1 for c in cuts if c < score_data["shown"])
                scores_output.append({
                    "score": score_data["shown"],
                    "band": band
                })
        
        output_people.append({
            "person": person_result["person"],
            "flat": person_result["flat"],
            "scores": scores_output
        })
    
    output_scales = []
    for scale_result in scales_results:
        output_scales.append({
            "scale": scale_result["scale"],
            "n": scale_result["n"],
            "mean": scale_result["mean"],
            "variance": scale_result["variance"]
        })
    
    return {
        "people": output_people,
        "scales": output_scales
    }

def count_valid_answers(answers, lowest, highest):
    return sum(1 for a in answers if a is not None and lowest <= a <= highest)

def is_valid_answer(answer, lowest, highest):
    return answer is not None and lowest <= a <= highest

def check_flat(answers, lowest, highest, flat_from):
    valid = [a for a in answers if a is not None and lowest <= a <= highest]
    if len(valid) < flat_from:
        return False
    return len(set(valid)) == 1

def calculate_score(scale, items, answers, lowest, highest, max_missing):
    # Find items for this scale
    scale_items = [(i, item) for i, item in enumerate(items) if item["scale"] == scale]
    
    if not scale_items:
        return None
    
    valid_scores = []
    missing_count = 0
    
    for idx, item in scale_items:
        answer = answers[idx]
        if answer is None or answer < lowest or answer > highest:
            missing_count += 1
        else:
            if item["reversed"]:
                score = lowest + highest - answer
            else:
                score = answer
            valid_scores.append(score)
    
    if missing_count > max_missing or not valid_scores:
        return None
    
    mean_valid = Fraction(sum(valid_scores), len(valid_scores))
    
    # Replace missing with mean
    all_scores = []
    for idx, item in scale_items:
        answer = answers[idx]
        if answer is None or answer < lowest or answer > highest:
            all_scores.append(mean_valid)
        else:
            if item["reversed"]:
                score = lowest + highest - answer
            else:
                score = answer
            all_scores.append(score)
    
    exact = sum(all_scores)
    shown = round(exact)
    
    return {"exact": exact, "shown": shown}

def add_fractions(f1, f2):
    n1, d1 = f1
    n2, d2 = f2
    return [n1 * d2 + n2 * d1, d1 * d2]

def reduce_fraction(num, den):
    num, den = (Fraction(num) / den).as_integer_ratio()
    if num == 0:
        return [0, 1]
    g = gcd(abs(num), abs(den))
    num //= g
    den //= g
    if den < 0:
        num = -num
        den = -den
    return [num, den]
