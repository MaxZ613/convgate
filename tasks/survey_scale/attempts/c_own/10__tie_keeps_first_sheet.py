import json
from fractions import Fraction
from fractions import Fraction
from math import gcd
from functools import reduce
from collections import defaultdict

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
    for idx, sheet in enumerate(sheets):
        person = sheet["person"]
        person_sheets[person].append((idx, sheet))
    
    selected_sheets = {}
    for person, sheet_list in person_sheets.items():
        # Count valid answers for each sheet
        best_idx = -1
        best_count = -1
        for idx, sheet in sheet_list:
            valid_count = sum(1 for ans in sheet["answers"] if ans is not None and lowest <= ans <= highest)
            if valid_count >= best_count:
                best_count = valid_count
                best_idx = idx
        selected_sheets[person] = sheets[best_idx]
    
    # Rebuild selected sheets in order
    selected_order = []
    for idx, sheet in enumerate(sheets):
        person = sheet["person"]
        for s_person, s_sheet in selected_sheets.items():
            if s_person == person and s_sheet is sheet:
                selected_order.append((person, sheet))
                selected_sheets.pop(s_person)
                break
    
    selected_order = []
    seen_persons = set()
    for idx, sheet in enumerate(sheets):
        person = sheet["person"]
        if person not in seen_persons:
            answers = sheet["answers"]
            valid_count = sum(1 for ans in answers if ans is not None and lowest <= ans <= highest)
            is_best = True
            for other_idx, other_sheet in enumerate(sheets):
                if other_sheet["person"] == person and other_idx > idx:
                    other_valid = sum(1 for ans in other_sheet["answers"] if ans is not None and lowest <= ans <= highest)
                    if other_valid > valid_count:
                        is_best = False
                        break
            if is_best:
                selected_order.append((person, sheet))
                seen_persons.add(person)
    
    # Identify scales in order of first appearance
    scale_order = []
    scale_set = set()
    for item in items:
        scale = item["scale"]
        if scale not in scale_set:
            scale_order.append(scale)
            scale_set.add(scale)
    
    # Process each selected sheet
    people_data = []
    all_exact_scores = defaultdict(list)
    
    for person, sheet in selected_order:
        answers = sheet["answers"]
        
        # Check if flat
        valid_answers = [ans for ans in answers if ans is not None and lowest <= ans <= highest]
        is_flat = False
        if len(valid_answers) >= flat_from and len(set(valid_answers)) == 1:
            is_flat = True
        
        # Calculate scores for each scale
        scores = []
        for scale in scale_order:
            # Get items for this scale
            scale_items = [(i, item) for i, item in enumerate(items) if item["scale"] == scale]
            
            if not scale_items:
                scores.append(None)
                continue
            
            # Get answers for this scale
            scale_answers = [(i, answers[i]) for i, item in scale_items]
            
            # Calculate valid item scores
            valid_item_scores = []
            missing_count = 0
            for i, ans in scale_answers:
                if ans is None or ans < lowest or ans > highest:
                    missing_count += 1
                else:
                    item_score = ans
                    if items[i]["reversed"]:
                        item_score = lowest + highest - ans
                    valid_item_scores.append(item_score)
            
            # Check if we can score this scale
            if missing_count > max_missing or len(valid_item_scores) == 0:
                scores.append(None)
                continue
            
            # Calculate exact score
            mean_valid = Fraction(sum(valid_item_scores), len(valid_item_scores))
            exact_score = sum(valid_item_scores) + missing_count * mean_valid
            
            # Round to nearest integer (half up)
            shown_score = int(exact_score + 0.5)
            
            # Calculate band
            band = sum(1 for cut in cuts if cut < shown_score)
            
            scores.append({"score": shown_score, "band": band})
            
            # Track for statistics (if not flat)
            if not is_flat:
                all_exact_scores[scale].append(exact_score)
        
        people_data.append({
            "person": person,
            "flat": is_flat,
            "scores": scores
        })
    
    # Calculate statistics for each scale
    scales_data = []
    for scale in scale_order:
        exact_scores = all_exact_scores[scale]
        n = len(exact_scores)
        
        if n == 0:
            scales_data.append({
                "scale": scale,
                "n": 0,
                "mean": None,
                "variance": None
            })
        else:
            mean_exact = sum(exact_scores) / n
            mean_frac = reduce_fraction(*(Fraction(sum(exact_scores)) / n).as_integer_ratio())
            
            if n == 1:
                scales_data.append({
                    "scale": scale,
                    "n": n,
                    "mean": mean_frac,
                    "variance": None
                })
            else:
                sum_sq_diff = sum((score - mean_exact) ** 2 for score in exact_scores)
                variance_frac = reduce_fraction(*(sum((x - Fraction(sum(exact_scores)) / n) ** 2 for x in map(Fraction, exact_scores)) / (n - 1)).as_integer_ratio())
                
                scales_data.append({
                    "scale": scale,
                    "n": n,
                    "mean": mean_frac,
                    "variance": variance_frac
                })
    
    return {
        "people": people_data,
        "scales": scales_data
    }

def reduce_fraction(num, den):
    if num == 0:
        return [0, 1]
    g = gcd(abs(num), abs(den))
    num //= g
    den //= g
    if den < 0:
        num = -num
        den = -den
    return [num, den]
