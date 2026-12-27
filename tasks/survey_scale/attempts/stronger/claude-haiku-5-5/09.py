from fractions import Fraction


def solve(data):
    lowest = data["lowest"]
    highest = data["highest"]
    items = data["items"]
    sheets = data["sheets"]
    max_missing = data["max_missing"]
    flat_from = data["flat_from"]
    cuts = data["cuts"]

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

    # Choose one sheet per person: most valid answers, ties -> last in sheets.
    best = {}  # person -> (valid_count, index)
    person_order = []
    for i, sh in enumerate(sheets):
        p = sh["person"]
        cnt = sum(1 for a in sh["answers"] if is_valid(a))
        if p not in best:
            person_order.append(p)
            best[p] = (cnt, i)
        else:
            bc, _ = best[p]
            if cnt >= bc:
                best[p] = (cnt, i)

    def band_of(score):
        return sum(1 for c in cuts if c < score)

    people_out = []
    # Per scale: list of exact scores (Fraction) for non-flat people.
    scale_scores = {s: [] for s in scale_order}

    for p in person_order:
        _, si = best[p]
        answers = sheets[si]["answers"]
        valid_vals = [a for a in answers if is_valid(a)]
        flat = len(valid_vals) >= flat_from and len(set(valid_vals)) == 1

        # Item scores for valid answers.
        item_score = {}
        for idx, a in enumerate(answers):
            if is_valid(a):
                if items[idx]["reversed"]:
                    item_score[idx] = lowest + highest - a
                else:
                    item_score[idx] = a

        scale_results = []
        for s in scale_order:
            idxs = scale_items[s]
            valid_idx = [i for i in idxs if i in item_score]
            missing = len(idxs) - len(valid_idx)
            if missing > max_missing or len(valid_idx) == 0:
                scale_results.append(None)
                continue
            mean_valid = Fraction(sum(item_score[i] for i in valid_idx), len(valid_idx))
            total = Fraction(sum(item_score[i] for i in valid_idx)) + mean_valid * missing
            # Round half up.
            shown = int((total + Fraction(1, 2)).__floor__())
            band = band_of(shown)
            scale_results.append({"score": shown, "band": band, "_exact": total})
            if not flat:
                scale_scores[s].append(total)

        people_out.append({"person": p, "flat": flat, "scores": [
            None if r is None else {"score": r["score"], "band": r["band"]}
            for r in scale_results
        ], "_exact": scale_results})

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
            if n == 1:
                var = None
            else:
                var = sum((v - m) ** 2 for v in vals) / (n - 1)
        scales_out.append({
            "scale": s,
            "n": n,
            "mean": None if mean is None else [mean.numerator, mean.denominator],
            "variance": None if var is None else [var.numerator, var.denominator],
        })

    for p in people_out:
        del p["_exact"]

    return {"people": people_out, "scales": scales_out}
