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

    # scales in order of first appearance
    scale_order = []
    scale_items = {}
    for idx, it in enumerate(items):
        s = it["scale"]
        if s not in scale_items:
            scale_items[s] = []
            scale_order.append(s)
        scale_items[s].append(idx)

    def valid(a):
        return a is not None and lowest <= a <= highest

    # choose one sheet per person: most valid answers, ties -> last in sheets
    best = {}  # person -> (count, index)
    person_order = []
    for si, sh in enumerate(sheets):
        p = sh["person"]
        cnt = sum(1 for a in sh["answers"][:n_items] if valid(a))
        if p not in best:
            person_order.append(p)
            best[p] = (cnt, si)
        else:
            bc, _ = best[p]
            if cnt >= bc:
                best[p] = (cnt, si)

    def item_score(idx, a):
        if items[idx]["reversed"]:
            return lowest + highest - a
        return a

    people_out = []
    # per person: list of exact scores per scale (Fraction or None), flat flag
    person_scores = {}
    for p in person_order:
        _, si = best[p]
        answers = list(sheets[si]["answers"])
        # pad / trim to n_items
        if len(answers) < n_items:
            answers = answers + [None] * (n_items - len(answers))
        answers = answers[:n_items]

        valid_vals = [a for a in answers if valid(a)]
        flat = (len(valid_vals) >= flat_from and len(valid_vals) > 0
                and len(set(valid_vals)) == 1)

        scores = []
        for s in scale_order:
            idxs = scale_items[s]
            valid_idx = [i for i in idxs if valid(answers[i])]
            missing = len(idxs) - len(valid_idx)
            if missing > max_missing or len(valid_idx) == 0:
                scores.append(None)
                continue
            vscores = [item_score(i, answers[i]) for i in valid_idx]
            total = sum(vscores)
            if missing > 0:
                mean_item = Fraction(sum(vscores), len(valid_idx))
                total = Fraction(total) + missing * mean_item
            else:
                total = Fraction(total)
            scores.append(total)
        person_scores[p] = (flat, scores)

    # statistics per scale
    scales_out = []
    for si_, s in enumerate(scale_order):
        vals = []
        for p in person_order:
            flat, scores = person_scores[p]
            if flat:
                continue
            sc = scores[si_]
            if sc is not None:
                vals.append(sc)
        n = len(vals)
        if n == 0:
            mean = None
            var = None
        else:
            total = sum(vals, Fraction(0))
            mean_f = total / n
            mean = [mean_f.numerator, mean_f.denominator]
            if n >= 2:
                ss = sum(((v - mean_f) ** 2 for v in vals), Fraction(0))
                var_f = ss / (n - 1)
                var = [var_f.numerator, var_f.denominator]
            else:
                var = None
        scales_out.append({"scale": s, "n": n, "mean": mean, "variance": var})

    def round_half_up(fr):
        # floor(fr + 1/2)
        import math
        return math.floor(fr + Fraction(1, 2))

    for p in person_order:
        flat, scores = person_scores[p]
        sc_list = []
        for sc in scores:
            if sc is None:
                sc_list.append(None)
            else:
                shown = round_half_up(sc)
                band = sum(1 for c in cuts if c < shown)
                sc_list.append({"score": int(shown), "band": int(band)})
        people_out.append({"person": p, "flat": bool(flat), "scores": sc_list})

    return {"people": people_out, "scales": scales_out}
