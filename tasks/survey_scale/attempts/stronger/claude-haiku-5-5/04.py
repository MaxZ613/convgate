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

    def valid(a):
        return a is not None and lowest <= a <= highest

    # choose one sheet per person
    best = {}  # person -> (count, index, sheet)
    person_order = []
    for i, sh in enumerate(sheets):
        p = sh["person"]
        ans = sh["answers"]
        cnt = sum(1 for a in ans if valid(a))
        if p not in best:
            person_order.append(p)
            best[p] = (cnt, i, sh)
        else:
            bc, bi, _ = best[p]
            if cnt >= bc:
                best[p] = (cnt, i, sh)

    def item_score(idx, a):
        if items[idx]["reversed"]:
            return lowest + highest - a
        return a

    people_out = []
    # per scale collected exact scores (non-flat)
    scale_scores = {s: [] for s in scale_order}

    for p in person_order:
        _, _, sh = best[p]
        ans = sh["answers"]
        valid_flags = [valid(a) for a in ans]
        vals = [a for a in ans if valid(a)]
        flat = len(vals) >= flat_from and len(set(vals)) == 1 if vals else False
        # flat requires at least flat_from valid answers, all same
        if len(vals) >= flat_from and len(vals) > 0 and len(set(vals)) == 1:
            flat = True
        else:
            flat = False

        scores_list = []
        for s in scale_order:
            idxs = scale_items[s]
            valid_idx = [i for i in idxs if valid_flags[i]]
            missing = len(idxs) - len(valid_idx)
            if missing > max_missing or len(valid_idx) == 0:
                scores_list.append(None)
                continue
            item_scores = {i: item_score(i, ans[i]) for i in valid_idx}
            total = Fraction(sum(item_scores.values()))
            if missing > 0:
                mean_item = Fraction(sum(item_scores.values()), len(valid_idx))
                total += mean_item * missing
            shown = int(total.numerator * 2 + total.denominator) // (2 * total.denominator)
            # floor(total + 1/2)
            shown = (2 * total.numerator + total.denominator) // (2 * total.denominator)
            band = sum(1 for c in cuts if c < shown)
            scores_list.append({"score": shown, "band": band, "_exact": total})
            if not flat:
                scale_scores[s].append(total)
        people_out.append({
            "person": p,
            "flat": flat,
            "scores": [
                None if e is None else {"score": e["score"], "band": e["band"]}
                for e in scores_list
            ],
        })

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
                var = sum(((v - m) ** 2 for v in vals), Fraction(0)) / (n - 1)
        scales_out.append({
            "scale": s,
            "n": n,
            "mean": None if mean is None else [mean.numerator, mean.denominator],
            "variance": None if var is None else [var.numerator, var.denominator],
        })

    return {"people": people_out, "scales": scales_out}
