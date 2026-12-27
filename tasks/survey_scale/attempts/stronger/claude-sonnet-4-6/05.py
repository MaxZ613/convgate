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

    # Scales in order of first appearance
    scales_order = []
    scales_seen = set()
    for item in items:
        s = item['scale']
        if s not in scales_seen:
            scales_order.append(s)
            scales_seen.add(s)

    # Items per scale
    scale_items = {s: [] for s in scales_order}
    for idx, item in enumerate(items):
        scale_items[item['scale']].append(idx)

    def count_valid(sheet):
        return sum(1 for ans in sheet['answers'] if ans is not None and lowest <= ans <= highest)

    # Pick best sheet per person (most valid, last on tie)
    best_sheet = {}  # person -> (sheet, original_index, valid_count)
    for idx, sheet in enumerate(sheets):
        person = sheet['person']
        valid = count_valid(sheet)
        if person not in best_sheet:
            best_sheet[person] = (sheet, idx, valid)
        else:
            _, prev_idx, prev_valid = best_sheet[person]
            if valid > prev_valid or (valid == prev_valid and idx > prev_idx):
                best_sheet[person] = (sheet, idx, valid)

    # Order by position in sheets
    people_ordered = sorted(best_sheet.values(), key=lambda x: x[1])

    def get_item_score(item_idx, answer):
        if answer is None or not (lowest <= answer <= highest):
            return None
        if items[item_idx]['reversed']:
            return lowest + highest - answer
        return answer

    def is_flat(sheet):
        raw_valid = [ans for ans in sheet['answers'] if ans is not None and lowest <= ans <= highest]
        if len(raw_valid) < flat_from:
            return False
        return len(set(raw_valid)) == 1

    def fraction_pair(f):
        # f is a Fraction, return [num, den] in lowest terms with positive den
        n, d = f.numerator, f.denominator
        # Fraction already in lowest terms with positive denominator
        return [n, d]

    result_people = []
    scale_exact_scores = {s: [] for s in scales_order}

    for sheet, sheet_idx, valid_count in people_ordered:
        person = sheet['person']
        answers = sheet['answers']
        flat = is_flat(sheet)

        scores_list = []
        for scale in scales_order:
            idxs = scale_items[scale]
            item_scores = [get_item_score(i, answers[i]) for i in idxs]
            valid_scores = [s for s in item_scores if s is not None]
            missing = len(item_scores) - len(valid_scores)

            if len(valid_scores) == 0 or missing > max_missing:
                scores_list.append(None)
                continue

            # Exact score using fractions
            sum_valid = sum(valid_scores)
            n_valid = len(valid_scores)
            # mean of valid = sum_valid / n_valid
            # exact = sum_valid + (sum_valid/n_valid)*missing
            # = sum_valid * (1 + missing/n_valid)
            # = sum_valid * (n_valid + missing) / n_valid
            # = sum_valid * total / n_valid
            total_items = len(item_scores)
            exact = Fraction(sum_valid * total_items, n_valid)

            # Round: half rounds up
            floored = int(exact)
            if exact < 0:
                # Handle negative (shouldn't happen with valid answers >= 0)
                floored = -(-exact.__floor__() if exact < 0 else exact.__floor__())
                floored = exact.__floor__()
            frac_part = exact - floored
            if frac_part >= Fraction(1, 2):
                score_shown = floored + 1
            else:
                score_shown = floored

            band = sum(1 for c in cuts if c < score_shown)
            scores_list.append({'score': score_shown, 'band': band})

            if not flat:
                scale_exact_scores[scale].append(exact)

        result_people.append({'person': person, 'flat': flat, 'scores': scores_list})

    result_scales = []
    for scale in scales_order:
        exacts = scale_exact_scores[scale]
        n = len(exacts)
        if n == 0:
            result_scales.append({'scale': scale, 'n': 0, 'mean': None, 'variance': None})
        elif n == 1:
            mean = exacts[0]
            result_scales.append({'scale': scale, 'n': 1, 'mean': fraction_pair(mean), 'variance': None})
        else:
            mean = Fraction(sum(exacts), n)
            variance = sum((x - mean) ** 2 for x in exacts) / (n - 1)
            result_scales.append({'scale': scale, 'n': n, 'mean': fraction_pair(mean), 'variance': fraction_pair(variance)})

    return {'people': result_people, 'scales': result_scales}
