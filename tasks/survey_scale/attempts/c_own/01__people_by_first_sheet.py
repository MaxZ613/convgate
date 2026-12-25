import json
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
    
    # Group sheets by person, keeping the one with most valid answers (last if tied)
    person_sheets = defaultdict(list)
    for sheet_idx, sheet in enumerate(sheets):
        person = sheet["person"]
        person_sheets[person].append((sheet_idx, sheet))
    
    # Select best sheet per person
    best_sheets = {}
    sheet_order = []
    for person in person_sheets:
        sheets_for_person = person_sheets[person]
        best_sheet = max(sheets_for_person, key=lambda x: (count_valid_answers(x[1]["answers"], lowest, highest), x[0]))
        best_sheets[person] = best_sheet[1]
        sheet_order.append(person)
    
    # Identify scales in order of first appearance
    scale_order = []
    scale_set = set()
    for item in items:
        scale = item["scale"]
        if scale not in scale_set:
            scale_order.append(scale)
            scale_set.add(scale)
    
    # Map item index to scale
    item_to_scale = {i: item["scale"] for i, item in enumerate(items)}
    item_reversed = {i: item["reversed"] for i, item in enumerate(items)}
    
    # Process each person
    people_results = []
    scale_scores = defaultdict(list)  # scale -> list of exact scores from non-flat people
    
    for person in sheet_order:
        sheet = best_sheets[person]
        answers = sheet["answers"]
        
        # Check if flat
        is_flat = check_flat(answers, lowest, highest, flat_from)
        
        # Calculate scores for each scale
        scores = []
        for scale in scale_order:
            score_data = calculate_scale_score(answers, items, scale, lowest, highest, max_missing, item_to_scale, item_reversed)
            scores.append(score_data)
            
            # Add to statistics if not flat and score exists
            if score_data is not None and not is_flat:
                exact_score = score_data["exact_score"]
                scale_scores[scale].append(exact_score)
        
        # Format scores with bands
        formatted_scores = []
        for score_data in scores:
            if score_data is None:
                formatted_scores.append(None)
            else:
                shown_score = score_data["shown_score"]
                band = sum(1 for cut in cuts if cut < shown_score)
                formatted_scores.append({"score": shown_score, "band": band})
        
        people_results.append({
            "person": person,
            "flat": is_flat,
            "scores": formatted_scores
        })
    
    # Calculate statistics for each scale
    scales_results = []
    for scale in scale_order:
        scores = scale_scores[scale]
        n = len(scores)
        
        if n == 0:
            scales_results.append({
                "scale": scale,
                "n": 0,
                "mean": None,
                "variance": None
            })
        else:
            # Mean
            total = sum(scores)
            mean_frac = [total, n]
            mean_frac = reduce_fraction(mean_frac[0], mean_frac[1])
            
            # Variance
            if n == 1:
                variance_frac = None
            else:
                mean_val = total / n
                sum_sq_diff = sum((score - mean_val) ** 2 for score in scores)
                variance_num = sum((score * n - total) ** 2 for score in scores)
                variance_den = n * n * (n - 1)
                variance_frac = reduce_fraction(variance_num, variance_den)
            
            scales_results.append({
                "scale": scale,
                "n": n,
                "mean": mean_frac,
                "variance": variance_frac
            })
    
    return {
        "people": people_results,
        "scales": scales_results
    }

def count_valid_answers(answers, lowest, highest):
    return sum(1 for ans in answers if ans is not None and lowest <= ans <= highest)

def check_flat(answers, lowest, highest, flat_from):
    valid_answers = [ans for ans in answers if ans is not None and lowest <= ans <= highest]
    if len(valid_answers) < flat_from:
        return False
    return all(ans == valid_answers[0] for ans in valid_answers)

def calculate_scale_score(answers, items, scale, lowest, highest, max_missing, item_to_scale, item_reversed):
    # Get items for this scale
    scale_indices = [i for i, item in enumerate(items) if item_to_scale[i] == scale]
    
    if not scale_indices:
        return None
    
    # Score each item
    item_scores = []
    for idx in scale_indices:
        ans = answers[idx]
        if ans is None or ans < lowest or ans > highest:
            item_scores.append(None)
        else:
            if item_reversed[idx]:
                score = lowest + highest - ans
            else:
                score = ans
            item_scores.append(score)
    
    # Count missing
    missing = sum(1 for s in item_scores if s is None)
    valid = [s for s in item_scores if s is not None]
    
    if missing > max_missing or not valid:
        return None
    
    # Replace missing with mean of valid
    if valid:
        mean_valid = Fraction(sum(valid), len(valid))
        filled_scores = [s if s is not None else mean_valid for s in item_scores]
    else:
        filled_scores = item_scores
    
    # Exact score
    exact_score = sum(filled_scores)
    
    # Shown score (round half up)
    shown_score = int(exact_score + 0.5)
    
    return {"exact_score": exact_score, "shown_score": shown_score}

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
