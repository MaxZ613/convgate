def solve(data):
    from math import gcd
    from fractions import Fraction
    
    lowest = data['lowest']
    highest = data['highest']
    items = data['items']
    sheets = data['sheets']
    max_missing = data['max_missing']
    flat_from = data['flat_from']
    cuts = data['cuts']
    
    # Identify scales in order of first appearance
    scale_order = []
    scale_set = set()
    for item in items:
        s = item['scale']
        if s not in scale_set:
            scale_order.append(s)
            scale_set.add(s)
    
    # Items per scale (indices)
    scale_items = {s: [] for s in scale_order}
    for idx, item in enumerate(items):
        scale_items[item['scale']].append(idx)
    
    # For each person, pick best sheet
    # best sheet = most valid answers, last if tied
    person_best = {}  # person -> (valid_count, sheet_index, sheet)
    for sheet_idx, sheet in enumerate(sheets):
        person = sheet['person']
        answers = sheet['answers']
        valid_count = sum(1 for a in answers if a is not None and lowest <= a <= highest)
        if person not in person_best:
            person_best[person] = (valid_count, sheet_idx, sheet)
        else:
            prev_valid, prev_idx, prev_sheet = person_best[person]
            if valid_count >= prev_valid:  # last if tied, so >= replaces
                person_best[person] = (valid_count, sheet_idx, sheet)
    
    # Order of people: order in which their chosen sheets appear in sheets
    person_sheet_order = []
    seen_persons = set()
    for sheet_idx, sheet in enumerate(sheets):
        person = sheet['person']
        if person not in seen_persons:
            # Check if this is their chosen sheet
            if person_best[person][1] == sheet_idx:
                person_sheet_order.append(person)
                seen_persons.add(person)
        # If we've seen them but their chosen sheet comes later, we need to reorder
    
    # Actually: people ordered by which sheet is used (position in sheets)
    person_to_sheet_idx = {p: info[1] for p, info in person_best.items()}
    people_ordered = sorted(person_best.keys(), key=lambda p: person_to_sheet_idx[p])
    
    # Process each person
    results = []
    scale_exact_scores = {s: [] for s in scale_order}  # for statistics (non-flat)
    
    for person in people_ordered:
        _, sheet_idx, sheet = person_best[person]
        answers = sheet['answers']
        
        # Compute item scores (None if missing/invalid)
        item_scores = []
        for idx, item in enumerate(items):
            a = answers[idx]
            if a is None or not (lowest <= a <= highest):
                item_scores.append(None)
            else:
                if item['reversed']:
                    item_scores.append(lowest + highest - a)
                else:
                    item_scores.append(a)
        
        # Check flat: at least flat_from valid answers, all same (before reversing)
        raw_valid = [answers[i] for i in range(len(items)) 
                     if answers[i] is not None and lowest <= answers[i] <= highest]
        is_flat = len(raw_valid) >= flat_from and len(set(raw_valid)) == 1
        
        # Compute scores per scale
        person_scores = []
        for s in scale_order:
            indices = scale_items[s]
            valid = [(i, item_scores[i]) for i in indices if item_scores[i] is not None]
            missing_count = len(indices) - len(valid)
            
            if missing_count > max_missing or len(valid) == 0:
                person_scores.append(None)
                continue
            
            valid_sum = sum(v for _, v in valid)
            valid_mean = Fraction(valid_sum, len(valid))
            exact_score = Fraction(valid_sum) + valid_mean * missing_count
            
            # Round half up
            floored = int(exact_score)
            frac_part = exact_score - floored
            if frac_part >= Fraction(1, 2):
                shown = floored + 1
            else:
                shown = floored
            
            band = sum(1 for c in cuts if c < shown)
            person_scores.append({'exact': exact_score, 'score': shown, 'band': band})
            
            if not is_flat:
                scale_exact_scores[s].append(exact_score)
        
        results.append({'person': person, 'flat': is_flat, 'scores': person_scores})
    
    # Build output people
    people_out = []
    for r in results:
        scores_out = []
        for ps in r['scores']:
            if ps is None:
                scores_out.append(None)
            else:
                scores_out.append({'score': ps['score'], 'band': ps['band']})
        people_out.append({'person': r['person'], 'flat': r['flat'], 'scores': scores_out})
    
    # Build scales output
    def to_frac(f):
        n = f.numerator
        d = f.denominator
        return [n, d]
    
    scales_out = []
    for s in scale_order:
        scores = scale_exact_scores[s]
        n = len(scores)
        if n == 0:
            mean_out = None
            var_out = None
        else:
            mean = sum(scores, Fraction(0)) / n
            mean_out = to_frac(mean)
            if n == 1:
                var_out = None
            else:
                var = sum((x - mean)**2 for x in scores) / (n - 1)
                var_out = to_frac(var)
        scales_out.append({'scale': s, 'n': n, 'mean': mean_out, 'variance': var_out})
    
    return {'people': people_out, 'scales': scales_out}
