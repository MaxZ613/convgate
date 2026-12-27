from fractions import Fraction

def solve(data):
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = data["cuts"]

    # scale order
    scale_order = []
    for it in items:
        if it["scale"] not in scale_order:
            scale_order.append(it["scale"])

    scale_items = {s: [] for s in scale_order}
    for idx, it in enumerate(items):
        scale_items[it["scale"]].append(idx)

    # pick best sheet per person
    best_sheet = {}  # person -> (valid_count, index_in_sheets, sheet)
    for i, sh in enumerate(sheets):
        person = sh["person"]
        answers = sh["answers"]
        valid_count = 0
        for idx, a in enumerate(answers):
            if a is not None and lowest <= a <= highest:
                valid_count += 1
        if person not in best_sheet:
            best_sheet[person] = (valid_count, i, sh)
        else:
            cur = best_sheet[person]
            if valid_count >= cur[0]:
                best_sheet[person] = (valid_count, i, sh)

    # order of people: order in which the sheets that are used stand in sheets
    used_indices = []
    for person, (vc, i, sh) in best_sheet.items():
        used_indices.append((i, person))
    used_indices.sort()

    people_results = []
    scale_scores = {s: [] for s in scale_order}  # list of exact scores (Fraction) for non-flat people

    for i, person in used_indices:
        vc, idx, sh = best_sheet[person]
        answers = sh["answers"]

        # determine valid answers (raw) for flatness check
        raw_valid = []
        for idx2, a in enumerate(answers):
            if a is not None and lowest <= a <= highest:
                raw_valid.append(a)

        is_flat = False
        if len(raw_valid) >= flat_from:
            if len(set(raw_valid)) == 1:
                is_flat = True

        scores_list = []
        for s in scale_order:
            item_idxs = scale_items[s]
            valid_scores = []
            n_missing = 0
            for ii in item_idxs:
                a = answers[ii] if ii < len(answers) else None
                if a is not None and lowest <= a <= highest:
                    it = items[ii]
                    if it["reversed"]:
                        sc = lowest + highest - a
                    else:
                        sc = a
                    valid_scores.append(sc)
                else:
                    n_missing += 1

            total_items = len(item_idxs)
            n_valid = len(valid_scores)

            if n_missing <= max_missing and n_valid >= 1:
                mean_valid = Fraction(sum(valid_scores), n_valid)
                exact_score = Fraction(sum(valid_scores)) + mean_valid * n_missing
                # round half up
                # exact_score is a Fraction
                floor_val = exact_score.numerator // exact_score.denominator
                frac_part = exact_score - floor_val
                if frac_part >= Fraction(1, 2):
                    rounded = floor_val + 1
                else:
                    rounded = floor_val
                # band
                band = sum(1 for c in cuts if c < rounded)
                scores_list.append({"score": rounded, "band": band})
                if not is_flat:
                    scale_scores[s].append(exact_score)
            else:
                scores_list.append(None)

        people_results.append({"person": person, "flat": is_flat, "scores": scores_list})

    scales_results = []
    for s in scale_order:
        scores = scale_scores[s]
        n = len(scores)
        if n == 0:
            mean_val = None
            var_val = None
        else:
            total = sum(scores, Fraction(0))
            mean_frac = total / n
            if n == 1:
                var_val = None
            else:
                sq_sum = sum((x - mean_frac) ** 2 for x in scores)
                var_frac = sq_sum / (n - 1)
                var_val = [var_frac.numerator, var_frac.denominator]
            mean_val = [mean_frac.numerator, mean_frac.denominator]
        scales_results.append({"scale": s, "n": n, "mean": mean_val, "variance": var_val})

    return {"people": people_results, "scales": scales_results}
