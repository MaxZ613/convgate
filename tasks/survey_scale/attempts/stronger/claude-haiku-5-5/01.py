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

    n_items = len(items)

    def is_valid(a):
        return a is not None and lowest <= a <= highest

    def item_score(idx, a):
        if items[idx]["reversed"]:
            return lowest + highest - a
        return a

    # choose one sheet per person: most valid answers, ties -> later in list
    best = {}  # person -> (count, index, sheet)
    person_order = []
    for pos, sh in enumerate(sheets):
        p = sh["person"]
        cnt = sum(1 for a in sh["answers"] if is_valid(a))
        if p not in best:
            person_order.append(p)
            best[p] = (cnt, pos, sh)
        else:
            bc, bp, _ = best[p]
            if cnt >= bc:
                best[p] = (cnt, pos, sh)

    # order people by the position of the sheet used
    used = sorted(((best[p][1], p) for p in person_order))
    people_out = []
    scale_scores = {s: [] for s in scale_order}  # exact scores of non-flat people

    for _, p in used:
        sh = best[p][2]
        answers = sh["answers"]
        valid_vals = [a for a in answers if is_valid(a)]
        flat = (len(valid_vals) >= flat_from and len(valid_vals) > 0
                and all(v == valid_vals[0] for v in valid_vals))

        scores = []
        for s in scale_order:
            idxs = scale_items[s]
            valid_idx = [i for i in idxs if is_valid(answers[i])]
            missing = len(idxs) - len(valid_idx)
            if missing > max_missing or len(valid_idx) == 0:
                scores.append(None)
                continue
            vals = {i: item_score(i, answers[i]) for i in valid_idx}
            total = Fraction(sum(vals.values()))
            if missing > 0:
                mean_item = Fraction(sum(vals.values()), len(valid_idx))
                total += mean_item * missing
            # round half up
            shown = int((total + Fraction(1, 2)).__floor__())
            band = sum(1 for c in cuts if c < shown)
            scores.append({"score": shown, "band": band, "_exact": total})
            if not flat:
                scale_scores[s].append(total)
        people_out.append((p, flat, scores))

    # build output people
    out_people = []
    for p, flat, scores in people_out:
        clean = []
        for sc in scores:
            if sc is None:
                clean.append(None)
            else:
                clean.append({"score": sc["score"], "band": sc["band"]})
        out_people.append({"person": p, "flat": flat, "scores": clean})

    # statistics
    scales_out = []
    for s in scale_order:
        vals = scale_scores[s]
        n = len(vals)
        if n == 0:
            mean = None
            var = None
        else:
            m = sum(vals, Fraction(0)) / n
            mean = m
            if n <= 1:
                var = None
            else:
                ss = sum(((v - m) ** 2 for v in vals), Fraction(0))
                var = ss / (n - 1)
        def fr(f):
            if f is None:
                return None
            return [int(f.numerator), int(f.denominator)]
        scales_out.append({"scale": s, "n": n, "mean": fr(mean), "variance": fr(var)})

    return {"people": out_people, "scales": scales_out}
