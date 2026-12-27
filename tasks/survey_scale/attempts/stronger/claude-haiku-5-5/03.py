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

    # choose one sheet per person: most valid answers, ties -> later in list
    best = {}  # person -> (valid_count, index, sheet)
    person_order = []
    for pos, sh in enumerate(sheets):
        p = sh["person"]
        valid = sum(1 for a in sh["answers"] if is_valid(a))
        if p not in best:
            person_order.append(p)
            best[p] = (valid, pos, sh)
        else:
            bv, bp, _ = best[p]
            if valid >= bv:
                best[p] = (valid, pos, sh)

    def band_of(score):
        return sum(1 for c in cuts if c < score)

    people_out = []
    # per-person computed data
    person_scores = {}  # person -> {scale: Fraction or None}
    person_flat = {}

    for p in person_order:
        _, _, sh = best[p]
        answers = sh["answers"]
        # item scores
        item_score = [None] * n_items
        for i in range(n_items):
            a = answers[i] if i < len(answers) else None
            if is_valid(a):
                if items[i]["reversed"]:
                    item_score[i] = lowest + highest - a
                else:
                    item_score[i] = a
        # flat check
        valid_raw = [answers[i] for i in range(min(n_items, len(answers))) if is_valid(answers[i])]
        flat = (len(valid_raw) >= flat_from and len(set(valid_raw)) == 1)
        person_flat[p] = flat

        sc = {}
        for s in scale_order:
            idxs = scale_items[s]
            valid_idx = [i for i in idxs if item_score[i] is not None]
            missing = len(idxs) - len(valid_idx)
            if missing > max_missing or len(valid_idx) == 0:
                sc[s] = None
                continue
            total = sum(item_score[i] for i in valid_idx)
            if missing > 0:
                mean_valid = Fraction(total, len(valid_idx))
                total = Fraction(total) + mean_valid * missing
            else:
                total = Fraction(total)
            sc[s] = total
        person_scores[p] = sc

    for p in person_order:
        out_scores = []
        for s in scale_order:
            v = person_scores[p][s]
            if v is None:
                out_scores.append(None)
            else:
                shown = int((v + Fraction(1, 2)) // 1)
                out_scores.append({"score": shown, "band": band_of(shown)})
        people_out.append({"person": p, "flat": person_flat[p], "scores": out_scores})

    scales_out = []
    for si, s in enumerate(scale_order):
        vals = []
        for p in person_order:
            if person_flat[p]:
                continue
            v = person_scores[p][s]
            if v is not None:
                vals.append(v)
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
                var = sum((x - m) ** 2 for x in vals) / (n - 1)

        def enc(f):
            if f is None:
                return None
            f = Fraction(f)
            return [f.numerator, f.denominator]

        scales_out.append({"scale": s, "n": n, "mean": enc(mean), "variance": enc(var)})

    return {"people": people_out, "scales": scales_out}
