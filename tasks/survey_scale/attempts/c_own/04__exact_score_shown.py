import json
from fractions import Fraction
from fractions import Fraction
from math import gcd
from collections import defaultdict
from functools import reduce

def solve(data):
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = data["cuts"]
    
    # Group sheets by person, keeping the one with most valid answers
    person_sheets = defaultdict(list)
    for sheet_idx, sheet in enumerate(sheets):
        person = sheet["person"]
        person_sheets[person].append((sheet_idx, sheet))
    
    # Select best sheet per person
    best_sheets = {}
    for person, sheet_list in person_sheets.items():
        best = max(sheet_list, key=lambda x: (count_valid(x[1]["answers"], lowest, highest), x[0]))
        best_sheets[person] = best
    
    # Process each selected sheet
    people_results = []
    scale_scores = defaultdict(list)
    scale_order = list(dict.fromkeys(item["scale"] for item in items))
    
    for sheet_idx in sorted(best_sheets.keys(), key=lambda p: best_sheets[p][0]):
        person = sheet_idx
        sheet_idx, sheet = best_sheets[person]
        answers = sheet["answers"]
        
        # Check if sheet is flat
        valid_answers = [a for a in answers if a is not None and lowest <= a <= highest]
        is_flat = len(valid_answers) >= flat_from and len(set(valid_answers)) == 1
        
        # Calculate scores for each scale
        scores_by_scale = {}
        for scale_name in [item["scale"] for item in items]:
            if scale_name not in scores_by_scale:
                score, band = calculate_scale_score(
                    items, answers, scale_name, lowest, highest, 
                    max_missing, cuts
                )
                scores_by_scale[scale_name] = (score, band)
                if scale_name not in scale_order:
                    scale_order.append(scale_name)
                
                # Collect scores for statistics (if not flat)
                if score is not None and not is_flat:
                    scale_scores[scale_name].append(score)
        
        # Build scores array in scale order
        scores_array = []
        for scale_name in scale_order:
            score, band = scores_by_scale.get(scale_name, (None, None))
            if score is not None:
                scores_array.append({"score": score, "band": band})
            else:
                scores_array.append(None)
        
        people_results.append({
            "person": person,
            "flat": is_flat,
            "scores": scores_array
        })
    
    # Calculate statistics for each scale
    scales_results = []
    for scale_name in scale_order:
        scores = scale_scores[scale_name]
        n = len(scores)
        
        if n == 0:
            scales_results.append({
                "scale": scale_name,
                "n": 0,
                "mean": None,
                "variance": None
            })
        else:
            mean_exact = sum(map(Fraction, scores)) / n
            mean_frac = fraction_from_float(mean_exact * n, n)
            
            if n == 1:
                scales_results.append({
                    "scale": scale_name,
                    "n": 1,
                    "mean": mean_frac,
                    "variance": None
                })
            else:
                sum_sq_diff = sum((s - mean_exact) ** 2 for s in scores)
                var_exact = sum_sq_diff / (n - 1)
                var_frac = fraction_from_float(sum_sq_diff, n - 1)
                
                scales_results.append({
                    "scale": scale_name,
                    "n": n,
                    "mean": mean_frac,
                    "variance": var_frac
                })
    
    return {
        "people": people_results,
        "scales": scales_results
    }

def count_valid(answers, lowest, highest):
    return sum(1 for a in answers if a is not None and lowest <= a <= highest)

def calculate_scale_score(items, answers, scale_name, lowest, highest, max_missing, cuts):
    scale_items = [(i, item) for i, item in enumerate(items) if item["scale"] == scale_name]
    
    valid_scores = []
    missing_count = 0
    
    for idx, item in scale_items:
        answer = answers[idx]
        if answer is None or answer < lowest or answer > highest:
            missing_count += 1
        else:
            score = answer
            if item["reversed"]:
                score = lowest + highest - answer
            valid_scores.append(score)
    
    if missing_count > max_missing or not valid_scores:
        return None, None
    
    if valid_scores:
        mean_score = Fraction(sum(valid_scores), len(valid_scores))
    else:
        mean_score = 0
    
    exact_score = 0
    for idx, item in scale_items:
        answer = answers[idx]
        if answer is None or answer < lowest or answer > highest:
            score = mean_score
        else:
            score = answer
            if item["reversed"]:
                score = lowest + highest - answer
        exact_score += score
    
    rounded_score = int(exact_score + 0.5)
    
    band = sum(1 for cut in cuts if cut < rounded_score)
    
    return exact_score, band

def fraction_from_float(numerator, denominator):
    numerator, denominator = (Fraction(numerator) / denominator).as_integer_ratio()
    if isinstance(numerator, (float, Fraction)):
        numerator = int(round(numerator * 1e9))
        denominator = int(denominator * 1e9)
    
    if numerator == 0:
        return [0, 1]
    
    g = gcd(abs(int(numerator)), abs(int(denominator)))
    num = int(numerator) // g
    den = int(denominator) // g
    
    if den < 0:
        num = -num
        den = -den
    
    return [num, den]
