import json
from fractions import Fraction
from math import floor

def solve(data):
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = data["cuts"]
    
    # Group sheets by person, keeping the one with most valid answers
    # If tied, keep the last one
    person_sheets = {}
    for sheet_idx, sheet in enumerate(sheets):
        person = sheet["person"]
        answers = sheet["answers"]
        
        # Count valid answers
        valid_count = sum(1 for a in answers if a is not None and lowest <= a <= highest)
        
        if person not in person_sheets:
            person_sheets[person] = (sheet_idx, valid_count, sheet)
        else:
            prev_idx, prev_valid, prev_sheet = person_sheets[person]
            if valid_count >= prev_valid:  # >= for "comes last" behavior
                person_sheets[person] = (sheet_idx, valid_count, sheet)
    
    # Build scale info
    scales_order = []
    scale_items = {}
    for item_idx, item in enumerate(items):
        scale = item["scale"]
        if scale not in scale_items:
            scales_order.append(scale)
            scale_items[scale] = []
        scale_items[scale].append(item_idx)
    
    # Determine who has flat sheets
    flat_people = set()
    for person, (_, _, sheet) in person_sheets.items():
        answers = sheet["answers"]
        valid_answers = [a for a in answers if a is not None and lowest <= a <= highest]
        if len(valid_answers) >= flat_from and len(set(valid_answers)) == 1:
            flat_people.add(person)
    
    # Compute scores for each person
    people_results = []
    scale_scores = {scale: [] for scale in scales_order}
    
    for person, (sheet_idx, _, sheet) in person_sheets.items():
        is_flat = person in flat_people
        answers = sheet["answers"]
        
        scores_for_person = []
        
        for scale in scales_order:
            item_indices = scale_items[scale]
            scale_answers = []
            
            for item_idx in item_indices:
                ans = answers[item_idx]
                if ans is not None and lowest <= ans <= highest:
                    # Apply reversal if needed
                    if items[item_idx]["reversed"]:
                        score = lowest + highest - ans
                    else:
                        score = ans
                    scale_answers.append(score)
            
            # Check if we can score this scale
            missing = len(item_indices) - len(scale_answers)
            if missing <= max_missing and len(scale_answers) > 0:
                # Calculate mean of valid answers
                mean_valid = Fraction(sum(scale_answers), len(scale_answers))
                
                # Replace missing values and compute exact score
                exact_score = 0
                for item_idx in item_indices:
                    ans = answers[item_idx]
                    if ans is not None and lowest <= ans <= highest:
                        if items[item_idx]["reversed"]:
                            score = lowest + highest - ans
                        else:
                            score = ans
                        exact_score += score
                    else:
                        exact_score += mean_valid
                
                # Round to nearest integer (half up)
                shown_score = floor(exact_score + 0.5)
                
                # Find band
                band = sum(1 for cut in cuts if cut < shown_score)
                
                scores_for_person.append({"score": shown_score, "band": band})
                
                # Add to scale statistics if not flat
                if not is_flat:
                    scale_scores[scale].append(exact_score)
            else:
                scores_for_person.append(None)
        
        people_results.append({
            "person": person,
            "flat": is_flat,
            "scores": scores_for_person
        })
    
    # Compute statistics for scales
    scales_results = []
    for scale in scales_order:
        scores = scale_scores[scale]
        n = len(scores)
        
        if n == 0:
            scales_results.append({
                "scale": scale,
                "n": n,
                "mean": None,
                "variance": None
            })
        else:
            mean_exact = sum(scores) / n
            mean_frac = Fraction(sum(scores), n)
            
            if n == 1:
                scales_results.append({
                    "scale": scale,
                    "n": n,
                    "mean": [mean_frac.numerator, mean_frac.denominator],
                    "variance": None
                })
            else:
                variance_exact = sum((s - mean_exact) ** 2 for s in scores) / (n - 1)
                variance_num = sum((Fraction(s) - mean_frac) ** 2 for s in scores)
                variance_frac = variance_num / (n - 1)
                
                scales_results.append({
                    "scale": scale,
                    "n": n,
                    "mean": [mean_frac.numerator, mean_frac.denominator],
                    "variance": [variance_frac.numerator, variance_frac.denominator]
                })
    
    return {
        "people": people_results,
        "scales": scales_results
    }
