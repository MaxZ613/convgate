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

    # scale order of first appearance
    scale_order = []
    for it in items:
        if it["scale"] not in scale_order:
            scale_order.append(it["scale"])

    # indices of items per scale
    scale_items = {s: [] for s in scale_order}
    for idx, it in enumerate(items):
        scale_items[it["scale"]].append(idx)

    # pick best sheet per person
    best_sheet = {}  # person -> (valid_count, index_in_sheets, sheet)
    for i, sh in enumerate(sheets):
        person = sh["person"]
        answers = sh["answers"]
        valid_count = 0
        for j, a in enumerate(answers):
            if a is not None and lowest <= a <= highest:
                valid_count += 1
        if person not in best_sheet:
            best_sheet[person] = (valid_count, i, sh)
        else:
            vc, idx, _ = best_sheet[person]
            if valid_count >= vc:
                best_sheet[person] = (valid_count, i, sh)

    # order of people: in order in which the sheets that are used stand in sheets
    used_indices = []
    person_to_idx = {}
    for person, (vc, idx, sh) in best_sheet.items():
        person_to_idx[person] = idx
    # sort persons by their used sheet's index in sheets
    persons_ordered = sorted(best_sheet.keys(), key=lambda p: person_to_idx[p])

    people_results = []
    # collect exact scores per scale for stats
    scale_scores = {s: [] for s in scale_order}  # list of Fraction, only non-flat

    for person in persons_ordered:
        vc, idx, sh = best_sheet[person]
        answers = sh["answers"]

        # determine flat
        valid_vals = []
        for a in answers:
            if a is not None and lowest <= a <= highest:
                valid_vals.append(a)
        is_flat = False
        if len(valid_vals) >= flat_from:
            if len(set(valid_vals)) == 1:
                is_flat = True

        scores_out = []
        for s in scale_order:
            idxs = scale_items[s]
            valid_scores = []
            missing_count = 0
            for j in idxs:
                a = answers[j] if j < len(answers) else None
                if a is not None and lowest <= a <= highest:
                    it = items[j]
                    if it["reversed"]:
                        score = lowest + highest - a
                    else:
                        score = a
                    valid_scores.append(score)
                else:
                    missing_count += 1
            total_items = len(idxs)
            n_valid = len(valid_scores)
            n_missing = missing_count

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
                scores_out.append({"score": rounded, "band": band})
                if not is_flat:
                    scale_scores[s].append(exact_score)
            else:
                scores_out.append(None)

        people_results.append({"person": person, "flat": is_flat, "scores": scores_out})

    # compute stats
    scales_out = []
    for s in scale_order:
        vals = scale_scores[s]
        n = len(vals)
        if n == 0:
            mean_frac = None
            var_frac = None
        else:
            mean_frac = sum(vals, Fraction(0)) / n
            if n == 1:
                var_frac = None
            else:
                ss = sum((v - mean_frac) ** 2 for v in vals)
                var_frac = ss / (n - 1)

        def frac_to_pair(f):
            if f is None:
                return None
            num = f.numerator
            den = f.denominator
            return [num, den]

        scales_out.append({
            "scale": s,
            "n": n,
            "mean": frac_to_pair(mean_frac),
            "variance": frac_to_pair(var_frac)
        })

    return {"people": people_results, "scales": scales_out}
