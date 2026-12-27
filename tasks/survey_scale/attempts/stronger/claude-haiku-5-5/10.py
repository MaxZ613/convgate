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

    def valid(a):
        return a is not None and lowest <= a <= highest

    # choose one sheet per person: most valid answers, ties -> last in sheets
    best = {}  # person -> (count, index, sheet)
    person_order = []
    for si, sh in enumerate(sheets):
        p = sh["person"]
        cnt = sum(1 for a in sh["answers"] if valid(a))
        if p not in best:
            person_order.append(p)
            best[p] = (cnt, si, sh)
        else:
            bc, bi, _ = best[p]
            if cnt >= bc:
                best[p] = (cnt, si, sh)

    def band_of(score):
        return sum(1 for c in cuts if c < score)

    people_out = []
    # per person info
    person_data = []  # (person, flat, scores dict scale->Fraction or None)
    for p in person_order:
        _, _, sh = best[p]
        answers = sh["answers"]
        # item scores
        iscore = [None] * n_items
        for idx in range(n_items):
            a = answers[idx] if idx < len(answers) else None
            if valid(a):
                if items[idx]["reversed"]:
                    iscore[idx] = lowest + highest - a
                else:
                    iscore[idx] = a
        # flatness
        valid_raw = [answers[i] for i in range(min(n_items, len(answers))) if valid(answers[i])]
        flat = False
        if len(valid_raw) >= flat_from and len(set(valid_raw)) == 1:
            flat = True

        scores = {}
        for s in scale_order:
            idxs = scale_items[s]
            v = [iscore[i] for i in idxs if iscore[i] is not None]
            miss = len(idxs) - len(v)
            if miss > max_missing or len(v) == 0:
                scores[s] = None
                continue
            mean_v = Fraction(sum(v), len(v))
            total = Fraction(sum(v))
            total += mean_v * miss
            scores[s] = total
        person_data.append((p, flat, scores))

        out_scores = []
        for s in scale_order:
            f = scores[s]
            if f is None:
                out_scores.append(None)
            else:
                # round half up
                shown = int((f + Fraction(1, 2)).__floor__())
                out_scores.append({"score": shown, "band": band_of(shown)})
        people_out.append({"person": p, "flat": flat, "scores": out_scores})

    scales_out = []
    for s in scale_order:
        vals = []
        for p, flat, scores in person_data:
            if flat:
                continue
            f = scores[s]
            if f is not None:
                vals.append(f)
        n = len(vals)
        if n == 0:
            mean = None
            var = None
        else:
            total = sum(vals, Fraction(0))
            m = total / n
            mean = m
            if n == 1:
                var = None
            else:
                ss = sum(((x - m) ** 2 for x in vals), Fraction(0))
                var = ss / (n - 1)

        def fr(x):
            if x is None:
                return None
            return [x.numerator, x.denominator]

        scales_out.append({"scale": s, "n": n, "mean": fr(mean), "variance": fr(var)})

    return {"people": people_out, "scales": scales_out}
