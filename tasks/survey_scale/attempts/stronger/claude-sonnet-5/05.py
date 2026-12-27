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

    # scales in order of first appearance
    scale_order = []
    scale_items = {}  # scale -> list of (index, reversed)
    for idx, it in enumerate(items):
        s = it["scale"]
        if s not in scale_items:
            scale_items[s] = []
            scale_order.append(s)
        scale_items[s].append((idx, it["reversed"]))

    # choose best sheet per person
    # track order of first appearance in sheets for output order (based on chosen sheet's position)
    best_sheet = {}  # person -> (valid_count, index_in_sheets, sheet)
    person_order = []  # order by position of chosen sheet in sheets list, but we need final order
    
    for i, sh in enumerate(sheets):
        person = sh["person"]
        answers = sh["answers"]
        valid_count = 0
        for idx in range(len(items)):
            a = answers[idx] if idx < len(answers) else None
            if a is not None and lowest <= a <= highest:
                valid_count += 1
        if person not in best_sheet:
            best_sheet[person] = (valid_count, i, sh)
        else:
            cur_count, cur_i, cur_sh = best_sheet[person]
            if valid_count >= cur_count:
                best_sheet[person] = (valid_count, i, sh)

    # determine output order of people: order in which the sheets that are used stand in sheets
    # i.e., order by the index of the chosen sheet in original sheets list
    people_list = []
    for person, (vc, i, sh) in best_sheet.items():
        people_list.append((i, person, sh))
    people_list.sort(key=lambda x: x[0])

    def round_half_up(frac):
        # frac is a Fraction
        # round half up to nearest integer
        floor_val = frac.numerator // frac.denominator
        remainder = frac - floor_val
        if remainder * 2 >= 1:
            return floor_val + 1
        else:
            return floor_val

    people_output = []
    scale_scores = {s: [] for s in scale_order}  # list of (exact_score) for people not flat, who have score

    for i, person, sh in people_list:
        answers = sh["answers"]
        # determine item scores (valid or None)
        item_score = [None] * len(items)
        valid_flags = [False] * len(items)
        for idx in range(len(items)):
            a = answers[idx] if idx < len(answers) else None
            if a is not None and lowest <= a <= highest:
                valid_flags[idx] = True
                rev = items[idx]["reversed"]
                if rev:
                    item_score[idx] = lowest + highest - a
                else:
                    item_score[idx] = a

        # flat check: based on raw answers before reversing
        valid_raw = []
        for idx in range(len(items)):
            a = answers[idx] if idx < len(answers) else None
            if a is not None and lowest <= a <= highest:
                valid_raw.append(a)
        is_flat = False
        if len(valid_raw) >= flat_from:
            if all(v == valid_raw[0] for v in valid_raw):
                is_flat = True

        scores_out = []
        for s in scale_order:
            its = scale_items[s]
            n_items = len(its)
            missing = 0
            valid_sum = Fraction(0)
            valid_count_s = 0
            for idx, rev in its:
                if valid_flags[idx]:
                    valid_sum += item_score[idx]
                    valid_count_s += 1
                else:
                    missing += 1
            if missing <= max_missing and valid_count_s >= 1:
                mean_valid = valid_sum / valid_count_s
                exact_score = valid_sum + mean_valid * missing
                exact_score = Fraction(exact_score)
                score_rounded = round_half_up(exact_score)
                # band
                band = sum(1 for c in cuts if c < score_rounded)
                scores_out.append({"score": score_rounded, "band": band})
                if not is_flat:
                    scale_scores[s].append(exact_score)
            else:
                scores_out.append(None)

        people_output.append({"person": person, "flat": is_flat, "scores": scores_out})

    # statistics
    scales_output = []
    for s in scale_order:
        vals = scale_scores[s]
        n = len(vals)
        if n == 0:
            mean = None
            variance = None
        else:
            total = sum(vals)
            mean_frac = total / n
            mean = [mean_frac.numerator, mean_frac.denominator]
            if n == 1:
                variance = None
            else:
                ss = Fraction(0)
                for v in vals:
                    diff = v - mean_frac
                    ss += diff * diff
                var_frac = ss / (n - 1)
                variance = [var_frac.numerator, var_frac.denominator]
        scales_output.append({"scale": s, "n": n, "mean": mean, "variance": variance})

    return {"people": people_output, "scales": scales_output}
