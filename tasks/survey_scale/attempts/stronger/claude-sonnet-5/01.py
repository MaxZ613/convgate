from fractions import Fraction
from math import gcd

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
        for a in answers:
            if a is not None and lowest <= a <= highest:
                valid_count += 1
        if person not in best_sheet:
            best_sheet[person] = (valid_count, i, sh)
        else:
            cur = best_sheet[person]
            if valid_count >= cur[0]:
                best_sheet[person] = (valid_count, i, sh)

    # order people by the order in which the chosen sheet appears in sheets
    # i.e., the index i of the chosen sheet determines order
    chosen = sorted(best_sheet.items(), key=lambda kv: kv[1][1])

    people_out = []
    scale_scores = {s: [] for s in scale_order}  # list of exact scores (Fraction) for non-flat people

    for person, (valid_count, idx, sh) in chosen:
        answers = sh["answers"]

        # determine flat
        is_flat = False
        if valid_count >= flat_from:
            # all valid answers same number (before reversing)
            vals = [a for a in answers if a is not None and lowest <= a <= highest]
            if len(vals) > 0 and all(v == vals[0] for v in vals):
                is_flat = True

        scores_list = []
        for scale in scale_order:
            idxs = scale_items[scale]
            valid_scores = []
            missing_count = 0
            for i_item in idxs:
                it = items[i_item]
                a = answers[i_item] if i_item < len(answers) else None
                if a is not None and lowest <= a <= highest:
                    if it["reversed"]:
                        sc = lowest + highest - a
                    else:
                        sc = a
                    valid_scores.append(sc)
                else:
                    missing_count += 1

            n_items = len(idxs)
            n_valid = len(valid_scores)
            n_missing = missing_count

            if n_valid >= 1 and n_missing <= max_missing:
                mean_val = Fraction(sum(valid_scores), n_valid)
                exact_score = Fraction(sum(valid_scores)) + mean_val * n_missing
                # round half up
                # exact_score is a Fraction
                num = exact_score.numerator
                den = exact_score.denominator
                # compute floor division with half up rounding
                # score = floor(exact_score + 1/2)
                shifted = exact_score + Fraction(1, 2)
                score_int = shifted.numerator // shifted.denominator
                # if shifted is negative and has fractional part, need floor behavior - but scores shouldn't be negative generally
                # Fraction numerator//denominator in Python does floor division correctly for Fraction too since numerator/denominator reduced
                score = score_int

                # band
                band = sum(1 for c in cuts if c < score)

                scores_list.append({"score": score, "band": band})

                if not is_flat:
                    scale_scores[scale].append(exact_score)
            else:
                scores_list.append(None)

        people_out.append({"person": person, "flat": is_flat, "scores": scores_list})

    # statistics
    scales_out = []
    for scale in scale_order:
        vals = scale_scores[scale]
        n = len(vals)
        if n == 0:
            mean_frac = None
            var_frac = None
        else:
            s = sum(vals, Fraction(0))
            mean_val = s / n
            if n == 1:
                var_frac = None
            else:
                ss = Fraction(0)
                for v in vals:
                    d = v - mean_val
                    ss += d * d
                var_val = ss / (n - 1)
                var_frac = [var_val.numerator, var_val.denominator]
            mean_frac = [mean_val.numerator, mean_val.denominator]

        scales_out.append({
            "scale": scale,
            "n": n,
            "mean": mean_frac,
            "variance": var_frac
        })

    return {"people": people_out, "scales": scales_out}
