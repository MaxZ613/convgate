from fractions import Fraction
from math import floor

def solve(data):
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = sorted(data["cuts"])

    # scale order
    scale_order = []
    scale_items = {}  # scale -> list of (item_index, reversed)
    for idx, it in enumerate(items):
        s = it["scale"]
        if s not in scale_items:
            scale_items[s] = []
            scale_order.append(s)
        scale_items[s].append((idx, it["reversed"]))

    n_items = len(items)

    # pick best sheet per person
    best_sheet = {}  # person -> (valid_count, order_index, sheet)
    for order_idx, sheet in enumerate(sheets):
        person = sheet["person"]
        answers = sheet["answers"]
        valid_count = 0
        for a in answers:
            if a is not None and lowest <= a <= highest:
                valid_count += 1
        if person not in best_sheet:
            best_sheet[person] = (valid_count, order_idx, sheet)
        else:
            cur = best_sheet[person]
            if valid_count >= cur[0]:
                # tie -> last in list, since order_idx increasing, >= works
                best_sheet[person] = (valid_count, order_idx, sheet)

    # order of people: order in which sheets used stand in sheets list
    # i.e. for each person, the order_idx of their chosen sheet determines position
    person_list = sorted(best_sheet.keys(), key=lambda p: best_sheet[p][1])

    people_results = []
    scale_scores_collect = {s: [] for s in scale_order}  # list of exact scores (Fraction) for stats, excluding flat

    for person in person_list:
        valid_count, order_idx, sheet = best_sheet[person]
        answers = sheet["answers"]

        # determine flat
        valid_vals = [a for a in answers if a is not None and lowest <= a <= highest]
        is_flat = False
        if len(valid_vals) >= flat_from:
            if len(set(valid_vals)) == 1:
                is_flat = True

        scores_out = []
        for s in scale_order:
            its = scale_items[s]
            valid_item_scores = []
            missing_count = 0
            for idx, rev in its:
                a = answers[idx]
                if a is not None and lowest <= a <= highest:
                    if rev:
                        score = lowest + highest - a
                    else:
                        score = a
                    valid_item_scores.append(score)
                else:
                    missing_count += 1

            n_valid = len(valid_item_scores)
            n_scale_items = len(its)

            if missing_count <= max_missing and n_valid >= 1:
                mean_valid = Fraction(sum(valid_item_scores), n_valid)
                exact_score = Fraction(sum(valid_item_scores)) + mean_valid * missing_count
                # round half up
                # exact_score is a Fraction
                num = exact_score.numerator
                den = exact_score.denominator
                # floor division with half-up rounding
                shifted = exact_score + Fraction(1, 2)
                rounded = floor(shifted)
                score_int = rounded

                band = 0
                for c in cuts:
                    if c < score_int:
                        band += 1

                scores_out.append({"score": score_int, "band": band})

                if not is_flat:
                    scale_scores_collect[s].append(exact_score)
            else:
                scores_out.append(None)

        people_results.append({
            "person": person,
            "flat": is_flat,
            "scores": scores_out
        })

    # statistics
    scales_out = []
    for s in scale_order:
        vals = scale_scores_collect[s]
        n = len(vals)
        if n == 0:
            mean_frac = None
            var_frac = None
        else:
            total = sum(vals)
            mean_val = total / n
            if n == 1:
                var_frac = None
            else:
                ss = sum((v - mean_val) ** 2 for v in vals)
                var_val = ss / (n - 1)
                var_frac = [var_val.numerator, var_val.denominator]
            mean_frac = [mean_val.numerator, mean_val.denominator]

        scales_out.append({
            "scale": s,
            "n": n,
            "mean": mean_frac,
            "variance": var_frac
        })

    return {
        "people": people_results,
        "scales": scales_out
    }
