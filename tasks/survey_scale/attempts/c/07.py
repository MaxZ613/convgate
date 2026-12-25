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
    
    # Group sheets by person, keeping the one with most valid answers (last if tie)
    person_sheets = {}
    for sheet_idx, sheet in enumerate(sheets):
        person = sheet["person"]
        answers = sheet["answers"]
        
        # Count valid answers
        valid_count = sum(1 for ans in answers if ans is not None and lowest <= ans <= highest)
        
        if person not in person_sheets or valid_count >= person_sheets[person][1]:
            person_sheets[person] = (sheet_idx, valid_count, sheet)
    
    # Build scale info
    scale_indices = {}  # scale_name -> list of item indices
    scale_order = []  # order scales first appear
    for item_idx, item in enumerate(items):
        scale = item["scale"]
        if scale not in scale_indices:
            scale_indices[scale] = []
            scale_order.append(scale)
        scale_indices[scale].append(item_idx)
    
    # Process each person
    people_results = []
    scale_scores = {scale: [] for scale in scale_order}  # exact scores for statistics
    
    for person_name in [sheets[idx[0]]["person"] for idx in sorted(person_sheets.values(), key=lambda x: x[0])]:
        sheet_idx, _, sheet = person_sheets[person_name]
        answers = sheet["answers"]
        
        # Check if flat
        valid_answers = [ans for ans in answers if ans is not None and lowest <= ans <= highest]
        is_flat = False
        if len(valid_answers) >= flat_from and len(set(valid_answers)) == 1:
            is_flat = True
        
        # Calculate scores for each scale
        scores = []
        for scale in scale_order:
            indices = scale_indices[scale]
            scale_answers = [answers[i] for i in indices]
            
            # Count valid and missing
            valid = []
            missing_count = 0
            for ans in scale_answers:
                if ans is not None and lowest <= ans <= highest:
                    # Apply reversal if needed
                    item_idx = indices[len(valid) + missing_count]
                    if items[item_idx]["reversed"]:
                        valid.append(lowest + highest - ans)
                    else:
                        valid.append(ans)
                else:
                    missing_count += 1
            
            # Check if we can score this scale
            if len(valid) > 0 and missing_count <= max_missing:
                # Calculate exact score with imputation
                if missing_count > 0:
                    mean_valid = sum(valid) / len(valid)
                    exact_score = sum(valid) + missing_count * mean_valid
                else:
                    exact_score = sum(valid)
                
                # Round to nearest integer (0.5 rounds up)
                shown_score = floor(exact_score + 0.5)
                
                # Find band
                band = sum(1 for cut in cuts if cut < shown_score)
                
                scores.append({"score": shown_score, "band": band, "exact": exact_score, "is_flat": is_flat})
                
                if not is_flat:
                    scale_scores[scale].append(exact_score)
            else:
                scores.append(None)
        
        people_results.append({
            "person": person_name,
            "flat": is_flat,
            "scores": [{"score": s["score"], "band": s["band"]} if s else None for s in scores]
        })
    
    # Calculate statistics for each scale
    scales_results = []
    for scale in scale_order:
        exact_scores = scale_scores[scale]
        n = len(exact_scores)
        
        if n == 0:
            scales_results.append({
                "scale": scale,
                "n": 0,
                "mean": None,
                "variance": None
            })
        else:
            # Calculate mean
            mean_exact = sum(exact_scores) / n
            mean_frac = Fraction(sum(exact_scores), n)
            
            # Calculate variance
            if n == 1:
                scales_results.append({
                    "scale": scale,
                    "n": n,
                    "mean": [mean_frac.numerator, mean_frac.denominator],
                    "variance": None
                })
            else:
                sum_sq_diff = sum((score - mean_exact) ** 2 for score in exact_scores)
                variance_frac = Fraction(sum_sq_diff).limit_denominator() / Fraction(n - 1)
                # More precise calculation
                variance_frac = Fraction(int(sum_sq_diff * (n-1)), (n-1) * (n-1))
                # Even better: use exact arithmetic
                sum_sq_diff_exact = sum(Fraction(score) ** 2 for score in exact_scores) * (n-1) - 2 * mean_frac * sum(Fraction(score) for score in exact_scores) * (n-1) + n * mean_frac**2 * (n-1)
                numerator_sum = sum((Fraction(score) - mean_frac) ** 2 for score in exact_scores)
                variance_frac = numerator_sum / (n - 1)
                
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
