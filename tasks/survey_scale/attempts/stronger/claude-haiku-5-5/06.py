from fractions import Fraction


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
    scale_items = {}
    for idx, it in enumerate(items):
        s = it["scale"]
        if s not in scale_items:
            scale_items[s] = []
            scale_order.append(s)
        scale_items[s].append(idx)

    def is_valid(a):
        return a is not None and lowest <= a <= highest

    def item_score(idx, a):
        if items[idx]["reversed"]:
            return lowest + highest - a
        return a

    # choose one sheet per person: most valid answers, ties -> last in sheets
    best = {}  # person -> (valid_count, sheet_index)
    person_order = []
    for si, sh in enumerate(sheets):
        p = sh["person"]
        cnt = sum(1 for a in sh["answers"] if is_valid(a))
        if p not in best:
            best[p] = (cnt, si)
            person_order.append(p)
        else:
            bc, bi = best[p]
            if cnt >= bc:
                best[p] = (cnt, si)

    def band_of(score_rounded):
        return sum(1 for c in cuts if c < score_rounded)

    def round_half_up(fr):
        # fr is Fraction, non-negative assumed generally; floor(fr + 1/2)
        return (fr + Fraction(1, 2)).__floor__()

    people_out = []
    # per person data for stats
    person_data = {}  # person -> (flat, scores dict scale -> Fraction or None)

    for p in person_order:
        _, si = best[p]
        answers = sheets[si]["answers"]
        valid_vals = [a for a in answers if is_valid(a)]
        flat = len(valid_vals) >= flat_from and len(set(valid_vals)) == 1
        scores = {}
        for s in scale_order:
            idxs = scale_items[s]
            valid_idx = [i for i in idxs if is_valid(answers[i])]
            missing = len(idxs) - len(valid_idx)
            if missing > max_missing or len(valid_idx) == 0:
                scores[s] = None
                continue
            scored = {i: item_score(i, answers[i]) for i in valid_idx}
            total = sum(scored.values())
            if missing > 0:
                mean_item = Fraction(sum(scored.values()), len(valid_idx))
                total = Fraction(total) + missing * mean_item
            else:
                total = Fraction(total)
            scores[s] = total
        person_data[p] = (flat, scores)

    for p in person_order:
        flat, scores = person_data[p]
        out_scores = []
        for s in scale_order:
            sc = scores[s]
            if sc is None:
                out_scores.append(None)
            else:
                r = round_half_up(sc)
                out_scores.append({"score": int(r), "band": band_of(r)})
        people_out.append({"person": p, "flat": flat, "scores": out_scores})

    scales_out = []
    for si_, s in enumerate(scale_order):
        vals = []
        for p in person_order:
            flat, scores = person_data[p]
            if flat:
                continue
            sc = scores[s]
            if sc is not None:
                vals.append(sc)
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

    return {"people": people_out, "scales": scales_out}
