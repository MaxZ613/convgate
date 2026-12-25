import json
from fractions import Fraction
from fractions import Fraction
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
    
    # Group items by scale and track order of first appearance
    scale_items = {}
    scale_order = []
    for idx, item in enumerate(items):
        scale = item["scale"]
        if scale not in scale_items:
            scale_items[scale] = []
            scale_order.append(scale)
        scale_items[scale].append(idx)
    
    # Select one sheet per person (most valid answers, last one if tie)
    person_sheets = {}
    for sheet_idx, sheet in enumerate(sheets):
        person = sheet["person"]
        answers = sheet["answers"]
        
        # Count valid answers
        valid_count = sum(1 for a in answers if a is not None and lowest <= a <= highest)
        
        if person not in person_sheets or valid_count >= person_sheets[person][1]:
            person_sheets[person] = (sheet_idx, valid_count, sheet)
    
    # Process each person
    results = []
    scale_scores = {scale: [] for scale in scale_order}
    
    for person, (sheet_idx, valid_count, sheet) in person_sheets.items():
        answers = sheet["answers"]
        
        # Check if flat
        valid_answers = [a for a in answers if a is not None and lowest <= a <= highest]
        is_flat = False
        if len(valid_answers) >= flat_from and len(set(valid_answers)) == 1:
            is_flat = True
        
        # Calculate scores for each scale
        scores = []
        for scale in scale_order:
            item_indices = scale_items[scale]
            scale_answers = [answers[i] for i in item_indices]
            
            # Apply reversing
            transformed = []
            for i, ans in enumerate(scale_answers):
                item_idx = item_indices[i]
                if ans is None or ans < lowest or ans > highest:
                    transformed.append(None)
                else:
                    if items[item_idx]["reversed"]:
                        transformed.append(lowest + highest - ans)
                    else:
                        transformed.append(ans)
            
            # Count valid and missing
            valid = [x for x in transformed if x is not None]
            missing = len(transformed) - len(valid)
            
            if missing <= max_missing and len(valid) > 0:
                # Calculate mean of valid answers
                mean_valid = Fraction(sum(valid), len(valid))
                
                # Replace missing with mean
                filled = []
                for x in transformed:
                    if x is None:
                        filled.append(mean_valid)
                    else:
                        filled.append(x)
                
                exact_score = sum(filled)
                shown_score = round(exact_score)
                
                # Find band
                band = sum(1 for c in cuts if c < shown_score)
                
                scores.append({"score": shown_score, "band": band, "exact": exact_score})
                
                if not is_flat:
                    scale_scores[scale].append(exact_score)
            else:
                scores.append(None)
        
        results.append({
            "person": person,
            "flat": is_flat,
            "scores": scores,
            "sheet_idx": sheet_idx
        })
    
    # Sort results by sheet index
    results.sort(key=lambda x: x["sheet_idx"])
    
    # Remove sheet_idx from results
    for r in results:
        del r["sheet_idx"]
    
    # Calculate statistics for each scale
    scales_output = []
    for scale in scale_order:
        scores_list = scale_scores[scale]
        n = len(scores_list)
        
        if n == 0:
            scales_output.append({
                "scale": scale,
                "n": n,
                "mean": None,
                "variance": None
            })
        else:
            mean_exact = sum(scores_list) / n
            mean_frac = to_fraction(sum(scores_list), n)
            
            if n == 1:
                scales_output.append({
                    "scale": scale,
                    "n": n,
                    "mean": mean_frac,
                    "variance": None
                })
            else:
                variance_exact = sum((x - mean_exact) ** 2 for x in scores_list) / (n - 1)
                variance_frac = to_fraction(
                    *(sum((x - Fraction(sum(scores_list)) / n) ** 2 for x in map(Fraction, scores_list)) / (n - 1)).as_integer_ratio()
                )
                scales_output.append({
                    "scale": scale,
                    "n": n,
                    "mean": mean_frac,
                    "variance": variance_frac
                })
    
    # Format output
    people_output = []
    for r in results:
        scores_out = []
        for s in r["scores"]:
            if s is None:
                scores_out.append(None)
            else:
                scores_out.append({"score": s["score"], "band": s["band"]})
        people_output.append({
            "person": r["person"],
            "flat": r["flat"],
            "scores": scores_out
        })
    
    return {
        "people": people_output,
        "scales": scales_output
    }

def to_fraction(num, denom):
    num, denom = (Fraction(num) / denom).as_integer_ratio()
    if num == 0:
        return [0, 1]
    g = gcd(abs(num), abs(denom))
    num //= g
    denom //= g
    if denom < 0:
        num = -num
        denom = -denom
    return [num, denom]
