from fractions import Fraction


def solve(data):
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = data["cuts"]

    n_items = len(items)

    # Scales in order of first appearance.
    scale_order = []
    scale_items = {}
    for idx, it in enumerate(items):
        s = it["scale"]
        if s not in scale_items:
            scale_items[s] = []
            scale_order.append(s)
        scale_items[s].append(idx)

    def is_valid(a):
        return a is not None and lowest <= a <= highest

    # Choose one sheet per person: most valid answers; ties -> last in list.
    best = {}  # person -> (valid_count, index)
    person_order = []
    for si, sh in enumerate(sheets):
        p = sh["person"]
        cnt = sum(1 for a in sh["answers"] if is_valid(a))
        if p not in best:
            person_order.append(p)
            best[p] = (cnt, si)
        else:
            bc, bi = best[p]
            if cnt >= bc:
                best[p] = (cnt, si)

    def band_of(score):
        return sum(1 for c in cuts if c < score)

    people_out = []
    scale_scores = {s: [] for s in scale_order}  # list of (Fraction score)
    # Collect per person data
    for p in person_order:
        _, si = best[p]
        answers = sheets[si]["answers"]
        valid_vals = [a for a in answers if is_valid(a)]
        flat = (len(valid_vals) >= flat_from and len(valid_vals) > 0
                and len(set(valid_vals)) == 1)

        # Item scores
        item_score = [None] * n_items
        for idx, it in enumerate(items):
            a = answers[idx]
            if is_valid(a):
                if it["reversed"]:
                    item_score[idx] = lowest + highest - a
                else:
                    item_score[idx] = a

        scores_list = []
        for s in scale_order:
            idxs = scale_items[s]
            valid_idx = [i for i in idxs if item_score[i] is not None]
            missing = len(idxs) - len(valid_idx)
            if missing > max_missing or len(valid_idx) == 0:
                scores_list.append(None)
                continue
            mean_valid = Fraction(sum(item_score[i] for i in valid_idx), len(valid_idx))
            total = Fraction(0)
            for i in idxs:
                if item_score[i] is not None:
                    total += item_score[i]
                else:
                    total += mean_valid
            # round half up
            shown = int((total + Fraction(1, 2)).__floor__())
            band = band_of(shown)
            scores_list.append({"score": shown, "band": band, "_exact": total,
                                "_flat": flat})
        people_out.append((p, flat, scores_list))

    # Statistics
    scales_out = []
    for k, s in enumerate(scale_order):
        vals = []
        for p, flat, sl in people_out:
            entry = sl[k]
            if entry is None or flat:
                continue
            vals.append(entry["_exact"])
        n = len(vals)
        if n == 0:
            mean = None
            var = None
        else:
            m = sum(vals, Fraction(0)) / n
            mean = [m.numerator, m.denominator]
            if n == 1:
                var = None
            else:
                ss = sum(((v - m) ** 2 for v in vals), Fraction(0))
                vv = ss / (n - 1)
                var = [vv.numerator, vv.denominator]
        scales_out.append({"scale": s, "n": n, "mean": mean, "variance": var})

    people_final = []
    for p, flat, sl in people_out:
        scores = []
        for entry in sl:
            if entry is None:
                scores.append(None)
            else:
                scores.append({"score": entry["score"], "band": entry["band"]})
        people_final.append({"person": p, "flat": flat, "scores": scores})

    return {"people": people_final, "scales": scales_out}
