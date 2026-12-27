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

    scale_item_idx = {s: [] for s in scale_order}
    for idx, it in enumerate(items):
        scale_item_idx[it["scale"]].append(idx)

    n_items = len(items)

    # select best sheet per person
    best_sheet = {}  # person -> (valid_count, order_index, sheet)
    order_counter = []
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

    # order of people: order in which the sheets that are used stand in sheets
    # i.e., order by the index i of the used sheet
    people_list = []
    for person, (vc, i, sh) in best_sheet.items():
        people_list.append((i, person, sh))
    people_list.sort(key=lambda x: x[0])

    def round_half_up(x: Fraction):
        # round to nearest whole, half rounds up (towards positive infinity)
        floor_val = x.numerator // x.denominator
        frac = x - floor_val
        if frac > Fraction(1, 2):
            return floor_val + 1
        elif frac == Fraction(1, 2):
            return floor_val + 1
        else:
            return floor_val

    def band_of(score_val):
        cnt = 0
        for c in cuts:
            if c < score_val:
                cnt += 1
        return cnt

    people_output = []
    # collect scale exact scores for people not flat
    scale_scores = {s: [] for s in scale_order}  # list of Fraction exact scores

    for i, person, sh in people_list:
        answers = sh["answers"]
        # compute item scores and validity
        item_valid = [False] * n_items
        item_score = [None] * n_items
        total_valid_count = 0
        for idx in range(n_items):
            a = answers[idx] if idx < len(answers) else None
            if a is not None and lowest <= a <= highest:
                item_valid[idx] = True
                total_valid_count += 1
                it = items[idx]
                if it["reversed"]:
                    sc = lowest + highest - a
                else:
                    sc = a
                item_score[idx] = sc

        # flat check
        is_flat = False
        if total_valid_count >= flat_from:
            # all valid answers (before reversing) are same number
            valid_answers = [answers[idx] for idx in range(n_items) if item_valid[idx]]
            if len(set(valid_answers)) == 1:
                is_flat = True

        scores_out = []
        for s in scale_order:
            idxs = scale_item_idx[s]
            valid_idxs = [idx for idx in idxs if item_valid[idx]]
            missing_count = len(idxs) - len(valid_idxs)
            if missing_count <= max_missing and len(valid_idxs) >= 1:
                # compute mean of valid item scores
                valid_scores = [item_score[idx] for idx in valid_idxs]
                mean_val = Fraction(sum(valid_scores), len(valid_scores))
                exact_score = Fraction(0)
                for idx in idxs:
                    if item_valid[idx]:
                        exact_score += item_score[idx]
                    else:
                        exact_score += mean_val
                score_rounded = round_half_up(exact_score)
                band = band_of(score_rounded)
                scores_out.append({"score": score_rounded, "band": band})
                if not is_flat:
                    scale_scores[s].append(exact_score)
            else:
                scores_out.append(None)

        people_output.append({"person": person, "flat": is_flat, "scores": scores_out})

    def frac_to_list(f: Fraction):
        return [f.numerator, f.denominator]

    scales_output = []
    for s in scale_order:
        vals = scale_scores[s]
        n = len(vals)
        if n == 0:
            mean_out = None
            var_out = None
        else:
            mean_f = sum(vals) / n
            if n == 1:
                var_out = None
            else:
                ss = sum((v - mean_f) ** 2 for v in vals)
                var_f = ss / (n - 1)
                var_out = frac_to_list(var_f)
            mean_out = frac_to_list(mean_f)
        scales_output.append({"scale": s, "n": n, "mean": mean_out, "variance": var_out})

    return {"people": people_output, "scales": scales_output}
