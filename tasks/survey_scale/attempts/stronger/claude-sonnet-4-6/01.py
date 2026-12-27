def solve(data):
    from fractions import Fraction
    from math import gcd
    
    lowest = data['lowest']
    highest = data['highest']
    items = data['items']
    sheets = data['sheets']
    max_missing = data['max_missing']
    flat_from = data['flat_from']
    cuts = data['cuts']
    
    # Identify scales in order of first appearance
    scales_order = []
    scales_seen = set()
    for item in items:
        s = item['scale']
        if s not in scales_seen:
            scales_order.append(s)
            scales_seen.add(s)
    
    # For each scale, which item indices belong to it
    scale_items = {s: [] for s in scales_order}
    for i, item in enumerate(items):
        scale_items[item['scale']].append(i)
    
    # One sheet per person: pick sheet with most valid answers, last if tie
    # Valid answer: within [lowest, highest]
    def count_valid(answers):
        return sum(1 for a in answers if a is not None and lowest <= a <= highest)
    
    # Group sheets by person, keeping last occurrence with max valid answers
    person_best = {}  # person -> (sheet_index, sheet)
    for idx, sheet in enumerate(sheets):
        person = sheet['person']
        valid_count = count_valid(sheet['answers'])
        if person not in person_best:
            person_best[person] = (idx, sheet, valid_count)
        else:
            prev_idx, prev_sheet, prev_valid = person_best[person]
            if valid_count >= prev_valid:  # last if tie, so >= takes later
                person_best[person] = (idx, sheet, valid_count)
    
    # Order people by their sheet's position in sheets
    people_ordered = sorted(person_best.values(), key=lambda x: x[0])
    
    # Process each person
    result_people = []
    # For statistics: scale -> list of exact scores (Fraction) for non-flat people
    scale_exact_scores = {s: [] for s in scales_order}
    
    for sheet_idx, sheet, total_valid in people_ordered:
        person = sheet['person']
        answers = sheet['answers']
        
        # Determine flat: at least flat_from valid answers and all same (before reversing)
        valid_raw = [a for a in answers if a is not None and lowest <= a <= highest]
        is_flat = len(valid_raw) >= flat_from and len(set(valid_raw)) == 1
        
        # Compute scores per scale
        person_scores = []
        for s in scales_order:
            idxs = scale_items[s]
            # Get valid item scores for this scale
            valid_item_scores = []
            missing_count = 0
            for i in idxs:
                a = answers[i]
                if a is None or not (lowest <= a <= highest):
                    missing_count += 1
                else:
                    # Apply reversal
                    if items[i]['reversed']:
                        score = lowest + highest - a
                    else:
                        score = a
                    valid_item_scores.append(score)
            
            # Check if person gets a score
            if missing_count > max_missing or len(valid_item_scores) == 0:
                person_scores.append(None)
                continue
            
            # Compute exact score using Fraction for precision
            mean_valid = Fraction(sum(valid_item_scores), len(valid_item_scores))
            # Sum: valid scores + missing_count * mean_valid
            exact_score = Fraction(sum(valid_item_scores)) + missing_count * mean_valid
            
            # Round to whole number, half rounds up
            floor_score = int(exact_score)
            frac_part = exact_score - floor_score
            if frac_part >= Fraction(1, 2):
                score_shown = floor_score + 1
            else:
                score_shown = floor_score
            
            # Band: number of cuts strictly below score_shown
            band = sum(1 for c in cuts if c < score_shown)
            
            person_scores.append({'score': score_shown, 'band': band})
            
            if not is_flat:
                scale_exact_scores[s].append(exact_score)
        
        result_people.append({'person': person, 'flat': is_flat, 'scores': person_scores})
    
    # Compute statistics per scale
    def to_fraction_pair(f):
        # Convert Fraction to [numerator, denominator] in lowest terms, positive denominator
        n, d = f.numerator, f.denominator
        if d < 0:
            n, d = -n, -d
        return [n, d]
    
    result_scales = []
    for s in scales_order:
        exact_scores = scale_exact_scores[s]
        n = len(exact_scores)
        if n == 0:
            mean_out = None
            var_out = None
        else:
            mean_f = Fraction(sum(exact_scores), n)
            mean_out = to_fraction_pair(mean_f)
            if n == 1:
                var_out = None
            else:
                var_f = sum((x - mean_f)**2 for x in exact_scores) / (n - 1)
                var_out = to_fraction_pair(var_f)
        result_scales.append({'scale': s, 'n': n, 'mean': mean_out, 'variance': var_out})
    
    return {'people': result_people, 'scales': result_scales}
