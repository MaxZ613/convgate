import json
from math import gcd
from collections import defaultdict
from fractions import Fraction

def solve(data):
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = data["cuts"]
    
    # Group sheets by person, keeping only the one with most valid answers
    person_sheets = defaultdict(lambda: {"sheet": None, "valid_count": -1})
    
    for sheet in sheets:
        person = sheet["person"]
        answers = sheet["answers"]
        
        # Count valid answers
        valid_count = sum(1 for ans in answers if ans is not None and lowest <= ans <= highest)
        
        # Keep this sheet if it has more valid answers
        if valid_count > person_sheets[person]["valid_count"]:
            person_sheets.pop(person)
            person_sheets[person] = {"sheet": sheet, "valid_count": valid_count}
    
    # Build scale info
    scales_order = []
    scale_items = defaultdict(list)
    for idx, item in enumerate(items):
        scale_name = item["scale"]
        if scale_name not in scale_items:
            scales_order.append(scale_name)
        scale_items[scale_name].append(idx)
    
    # Process each person
    people_results = []
    scale_scores = defaultdict(list)  # scale -> list of exact scores
    
    for person, person_data in person_sheets.items():
        sheet = person_data["sheet"]
        answers = sheet["answers"]
        
        # Check if flat
        valid_answers = [ans for ans in answers if ans is not None and lowest <= ans <= highest]
        is_flat = len(valid_answers) >= flat_from and len(set(valid_answers)) == 1
        
        # Calculate scores for each scale
        scores = []
        for scale_name in scales_order:
            item_indices = scale_items[scale_name]
            scale_answers = [answers[i] for i in item_indices]
            
            # Score items (apply reversal)
            scored_items = []
            valid_scored = []
            for idx, ans in zip(item_indices, scale_answers):
                if ans is not None and lowest <= ans <= highest:
                    if items[idx]["reversed"]:
                        scored = lowest + highest - ans
                    else:
                        scored = ans
                    scored_items.append(scored)
                    valid_scored.append(scored)
            
            # Check if we can score this scale
            missing_count = len(scale_answers) - len(valid_scored)
            if missing_count <= max_missing and len(valid_scored) > 0:
                # Calculate mean of valid answers
                if valid_scored:
                    mean_valid = Fraction(sum(valid_scored), len(valid_scored))
                else:
                    mean_valid = 0
                
                # Replace missing with mean
                exact_score = 0
                for idx, ans in zip(item_indices, scale_answers):
                    if ans is not None and lowest <= ans <= highest:
                        if items[idx]["reversed"]:
                            scored = lowest + highest - ans
                        else:
                            scored = ans
                        exact_score += scored
                    else:
                        exact_score += mean_valid
                
                # Round to nearest int (0.5 rounds up)
                shown_score = int(exact_score + 0.5)
                
                # Find band
                band = sum(1 for cut in cuts if cut < shown_score)
                
                scores.append({"score": shown_score, "band": band, "exact": exact_score})
                
                if not is_flat:
                    scale_scores[scale_name].append(exact_score)
            else:
                scores.append(None)
        
        people_results.append({
            "person": person,
            "flat": is_flat,
            "scores": scores
        })
    
    # Calculate statistics for each scale
    scales_results = []
    for scale_name in scales_order:
        exact_scores = scale_scores[scale_name]
        n = len(exact_scores)
        
        if n == 0:
            scales_results.append({
                "scale": scale_name,
                "n": n,
                "mean": None,
                "variance": None
            })
        else:
            # Mean as fraction
            mean_num = sum(exact_scores)
            mean_num, mean_denom = (Fraction(mean_num) / n).as_integer_ratio()
            g = gcd(mean_num, mean_denom)
            mean = [mean_num // g, mean_denom // g]
            
            if n == 1:
                scales_results.append({
                    "scale": scale_name,
                    "n": n,
                    "mean": mean,
                    "variance": None
                })
            else:
                # Variance as fraction
                mean_val = mean_num / mean_denom
                sum_sq_diff = sum((x - mean_val) ** 2 for x in exact_scores)
                
                # Use Fraction for exact arithmetic
                frac_sum_sq_diff = sum(Fraction(x).limit_denominator() - Fraction(mean_num, mean_denom) for x in exact_scores)
                frac_sum_sq_diff = sum((Fraction(x) - Fraction(mean_num, mean_denom)) ** 2 for x in exact_scores)
                
                variance_frac = frac_sum_sq_diff / (n - 1)
                variance = [variance_frac.numerator, variance_frac.denominator]
                
                scales_results.append({
                    "scale": scale_name,
                    "n": n,
                    "mean": mean,
                    "variance": variance
                })
    
    # Format output
    output_people = []
    for person_result in people_results:
        output_scores = []
        for score_data in person_result["scores"]:
            if score_data is None:
                output_scores.append(None)
            else:
                output_scores.append({"score": score_data["score"], "band": score_data["band"]})
        
        output_people.append({
            "person": person_result["person"],
            "flat": person_result["flat"],
            "scores": output_scores
        })
    
    return {
        "people": output_people,
        "scales": scales_results
    }
