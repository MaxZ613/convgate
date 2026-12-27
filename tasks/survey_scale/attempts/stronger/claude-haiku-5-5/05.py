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

    def valid(a):
        return a is not None and lowest <= a <= highest

    # Choose one sheet per person: most valid answers, ties -> last in sheets.
    chosen = {}  # person -> (valid_count, index, sheet)
    person_order = []
    for pos, sh in enumerate(sheets):
        p = sh["person"]
        cnt = sum(1 for a in sh["answers"] if valid(a))
        if p not in chosen:
            person_order.append(p)
            chosen[p] = (cnt, pos, sh)
        else:
            best_cnt, _, _ = chosen[p]
            if cnt >= best_cnt:
                chosen[p] = (cnt, pos, sh)

    def band_of(score):
        return sum(1 for c in cuts if c < score)

    def round_half_up(fr):
        # fr is a Fraction, nonnegative typically; floor(fr + 1/2)
        return int((fr + Fraction(1, 2)).__floor__())

    people_out = []
    # per-scale list of exact scores (Fractions) for non-flat people
    scale_scores = {s: [] for s in scale_order}

    for p in person_order:
        _, _, sh = chosen[p]
        answers = sh["answers"]
        # Flat check
        valid_all = [a for a in answers if valid(a)]
        flat = False
        if len(valid_all) >= flat_from and len(set(valid_all)) == 1:
            flat = True

        # Item scores
        item_score = [None] * len(items)
        for idx, it in enumerate(items):
            a = answers[idx] if idx < len(answers) else None
            if valid(a):
                if it["reversed"]:
                    item_score[idx] = lowest + highest - a
                else:
                    item_score[idx] = a

        scores_out = []
        for s in scale_order:
            idxs = scale_items[s]
            vals = [item_score[i] for i in idxs if item_score[i] is not None]
            missing = len(idxs) - len(vals)
            if missing > max_missing or len(vals) == 0:
                scores_out.append(None)
                continue
            mean_v = Fraction(sum(vals), len(vals))
            total = Fraction(sum(vals))
            total += mean_v * missing
            shown = round_half_up(total)
            scores_out.append({"score": shown, "band": band_of(shown)})
            if not flat:
                scale_scores[s].append(total)

        people_out.append({"person": p, "flat": flat, "scores": scores_out})

    scales_out = []
    for s in scale_order:
        xs = scale_scores[s]
        n = len(xs)
        if n == 0:
            mean = None
            var = None
        else:
            m = sum(xs, Fraction(0)) / n
            mean = m
            if n <= 1:
                var = None
            else:
                ss = sum(((x - m) ** 2 for x in xs), Fraction(0))
                var = ss / (n - 1)

        def fr_out(f):
            if f is None:
                return None
            return [int(f.numerator), int(f.denominator)]

        scales_out.append({
            "scale": s,
            "n": n,
            "mean": fr_out(mean),
            "variance": fr_out(var),
        })

    return {"people": people_out, "scales": scales_out}
