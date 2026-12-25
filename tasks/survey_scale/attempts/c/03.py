import json
from fractions import Fraction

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
    
    # Determine which scales exist and their order
    scales_order = []
    scales_set = set()
    for item in items:
        scale_name = item["scale"]
        if scale_name not in scales_set:
            scales_order.append(scale_name)
            scales_set.add(scale_name)
    
    # Determine which items belong to each scale
    scale_items = {name: [] for name in scales_order}
    for item_idx, item in enumerate(items):
        scale_items[item["scale"]].append(item_idx)
    
    # Process each person
    people_results = []
    scale_scores = {name: [] for name in scales_order}
    
    for person in sorted(person_sheets.keys(), key=lambda p: person_sheets[p][0]):
        sheet_idx, _, sheet = person_sheets[person]
        answers = sheet["answers"]
        
        # Check if flat
        valid_answers = [ans for ans in answers if ans is not None and lowest <= ans <= highest]
        is_flat = False
        if len(valid_answers) >= flat_from and len(set(valid_answers)) == 1:
            is_flat = True
        
        # Calculate scores for each scale
        scores = []
        for scale_name in scales_order:
            scale_item_indices = scale_items[scale_name]
            scale_answers = []
            missing_count = 0
            
            for item_idx in scale_item_indices:
                ans = answers[item_idx] if item_idx < len(answers) else None
                if ans is None or ans < lowest or ans > highest:
                    missing_count += 1
                else:
                    # Apply reversal if needed
                    if items[item_idx]["reversed"]:
                        ans = lowest + highest - ans
                    scale_answers.append(ans)
            
            # Check if we can score this scale
            if missing_count <= max_missing and len(scale_answers) > 0:
                # Calculate mean of valid answers as fraction
                mean_valid_frac = Fraction(sum(scale_answers), len(scale_answers))
                
                # Total with replaced missing values
                total_frac = sum(Fraction(ans) for ans in scale_answers) + mean_valid_frac * missing_count
                
                # Round to nearest integer (half up)
                score_shown = int(total_frac + Fraction(1, 2))
                
                # Find band
                band = sum(1 for cut in cuts if cut < score_shown)
                
                scores.append({"score": score_shown, "band": band})
                
                if not is_flat:
                    scale_scores[scale_name].append(total_frac)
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
                "n": 0,
                "mean": None,
                "variance": None
            })
        else:
            # Calculate mean
            mean_frac = sum(exact_scores) / n
            
            # Calculate variance
            if n == 1:
                scales_results.append({
                    "scale": scale_name,
                    "n": 1,
                    "mean": [mean_frac.numerator, mean_frac.denominator],
                    "variance": None
                })
            else:
                variance_frac = sum((score - mean_frac) ** 2 for score in exact_scores) / (n - 1)
                
                scales_results.append({
                    "scale": scale_name,
                    "n": n,
                    "mean": [mean_frac.numerator, mean_frac.denominator],
                    "variance": [variance_frac.numerator, variance_frac.denominator]
                })
    
    return {
        "people": people_results,
        "scales": scales_results
    }
