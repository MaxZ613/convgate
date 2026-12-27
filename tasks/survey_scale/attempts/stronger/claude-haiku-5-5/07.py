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
    chosen = {}  # person -> (sheet_index, sheet)
    person_order = []
    for si, sh in enumerate(sheets):
        p = sh["person"]
        cnt = sum(1 for a in sh["answers"] if valid(a))
        if p not in chosen:
            chosen[p] = (cnt, si, sh)
            person_order.append(p)
        else:
            best_cnt, _, _ = chosen[p]
            if cnt >= best_cnt:
                chosen[p] = (cnt, si, sh)

    def band_of(score):
        return sum(1 for c in cuts if c < score)

    def round_half_up(fr):
        # fr is a Fraction; floor(fr + 1/2)
        return (fr + Fraction(1, 2)).__floor__()

    people_out = []
    # per scale list of exact scores (Fractions) for non-flat people
    scale_scores = {s: [] for s in scale_order}

    for p in person_order:
        _, _, sh = chosen[p]
        answers = sh["answers"]
        # item scores
        item_score = []
        for idx, it in enumerate(items):
            a = answers[idx] if idx < len(answers) else None
            if valid(a):
                if it["reversed"]:
                    item_score.append(lowest + highest - a)
                else:
                    item_score.append(a)
            else:
                item_score.append(None)

        # flat check
        valid_raw = [answers[i] for i in range(len(items))
                     if i < len(answers) and valid(answers[i])]
        flat = False
        if len(valid_raw) >= flat_from and len(set(valid_raw)) == 1:
            flat = True

        scores = []
        for s in scale_order:
            idxs = scale_items[s]
            valid_idx = [i for i in idxs if item_score[i] is not None]
            missing = len(idxs) - len(valid_idx)
            if missing > max_missing or len(valid_idx) == 0:
                scores.append(None)
                continue
            total = Fraction(sum(item_score[i] for i in valid_idx))
            mean_valid = total / len(valid_idx)
            total += mean_valid * missing
            scores.append(total)

        out_scores = []
        for s_i, s in enumerate(scale_order):
            sc = scores[s_i]
            if sc is None:
                out_scores.append(None)
            else:
                shown = round_half_up(sc)
                out_scores.append({"score": shown, "band": band_of(shown)})
                if not flat:
                    scale_scores[s].append(sc)
        people_out.append({"person": p, "flat": flat, "scores": out_scores})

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
                var = sum(((v - m) ** 2 for v in vals), Fraction(0)) / (n - 1)

        def enc(f):
            if f is None:
                return None
            return [f.numerator, f.denominator]

        scales_out.append({"scale": s, "n": n, "mean": enc(mean), "variance": enc(var)})

    return {"people": people_out, "scales": scales_out}
