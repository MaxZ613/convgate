import json
from fractions import Fraction
from collections import defaultdict
from math import gcd
from functools import reduce

def solve(data):
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = data["cuts"]
    
    # Helper function to reduce fractions
    def reduce_fraction(num, denom):
        num, denom = (Fraction(num) / denom).as_integer_ratio()
        if num == 0:
            return [0, 1]
        g = gcd(abs(num), abs(denom))
        return [num // g, denom // g]
    
    # Helper function to round half up
    def round_half_up(x):
        return int(x + 0.5)
    
    # Process sheets to get one per person with most valid answers
    person_sheets = defaultdict(list)
    for sheet in sheets:
        person_sheets[sheet["person"]].append(sheet)
    
    # Select best sheet per person
    best_sheets = {}
    best_sheets_order = []
    for person, person_sheet_list in person_sheets.items():
        best_sheet = None
        best_valid_count = -1
        for sheet in person_sheet_list:
            valid_count = sum(1 for ans in sheet["answers"] if ans is not None and lowest <= ans <= highest)
            if valid_count >= best_valid_count:
                best_valid_count = valid_count
                best_sheet = sheet
        best_sheets[person] = best_sheet
        best_sheets_order.append(person)
    
    # Identify scales in order
    scale_order = []
    scale_set = set()
    for item in items:
        scale_name = item["scale"]
        if scale_name not in scale_set:
            scale_order.append(scale_name)
            scale_set.add(scale_name)
    
    # Map items to scales
    items_per_scale = defaultdict(list)
    for idx, item in enumerate(items):
        items_per_scale[item["scale"]].append(idx)
    
    # Detect flat sheets
    flat_sheets = set()
    for person, sheet in best_sheets.items():
        valid_answers = [ans for ans in sheet["answers"] if ans is not None and lowest <= ans <= highest]
        if len(valid_answers) >= flat_from and len(set(valid_answers)) == 1:
            flat_sheets.add(person)
    
    # Calculate scores
    people_results = []
    scale_scores = defaultdict(list)
    
    for person in best_sheets_order:
        sheet = best_sheets[person]
        is_flat = person in flat_sheets
        
        scores = []
        for scale_name in scale_order:
            scale_items = items_per_scale[scale_name]
            answers = [sheet["answers"][i] for i in scale_items]
            
            # Filter valid answers
            valid_answers = []
            valid_indices = []
            for idx, ans in enumerate(answers):
                if ans is not None and lowest <= ans <= highest:
                    # Apply reversal if needed
                    item_idx = scale_items[idx]
                    if items[item_idx]["reversed"]:
                        ans = lowest + highest - ans
                    valid_answers.append(ans)
                    valid_indices.append(idx)
            
            missing_count = len(answers) - len(valid_answers)
            
            if missing_count <= max_missing and len(valid_answers) >= 1:
                # Calculate mean of valid answers
                mean_valid = Fraction(sum(valid_answers), len(valid_answers))
                
                # Replace missing with mean
                exact_score = sum(valid_answers)
                exact_score += missing_count * mean_valid
                
                # Round to whole number
                shown_score = round_half_up(exact_score)
                
                # Calculate band
                band = sum(1 for cut in cuts if cut < shown_score)
                
                scores.append({"score": shown_score, "band": band})
                
                if not is_flat:
                    scale_scores[scale_name].append(exact_score)
            else:
                scores.append(None)
        
        people_results.append({
            "person": person,
            "flat": is_flat,
            "scores": scores
        })
    
    # Calculate statistics per scale
    scales_results = []
    for scale_name in scale_order:
        exact_scores = scale_scores[scale_name]
        n = len(exact_scores)
        
        if n == 0:
            scales_results.append({
                "scale": scale_name,
                "n": 0,
                "mean": None,
                "variance": None
            })
        else:
            mean_exact = sum(exact_scores) / n
            mean_frac = reduce_fraction(sum(exact_scores), n)
            
            if n == 1:
                variance_frac = None
            else:
                sum_sq_diff = sum((x - mean_exact) ** 2 for x in exact_scores)
                variance_num = sum((x * n - sum(exact_scores)) ** 2 for x in exact_scores)
                variance_denom = n * n * (n - 1)
                variance_frac = reduce_fraction(variance_num, variance_denom)
            
            scales_results.append({
                "scale": scale_name,
                "n": n,
                "mean": mean_frac,
                "variance": variance_frac
            })
    
    return {
        "people": people_results,
        "scales": scales_results
    }
