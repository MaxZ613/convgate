def solve(data):
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    n = len(samples)
    indexed = [(samples[i]["time"], samples[i]["value"], i) for i in range(n)]
    # process order: by time ascending, ties by original index ascending
    order = sorted(range(n), key=lambda i: (samples[i]["time"], i))

    # is_missing_effective[i] : True if originally null or flagged
    is_missing_eff = [False]*n
    for i in range(n):
        if samples[i]["value"] is None:
            is_missing_eff[i] = True

    results = [None]*n

    def round_half_to_zero(x):
        # x is a fraction (numerator, denominator) or float; implement precisely with Fraction-like logic
        from fractions import Fraction
        f = Fraction(x)
        floor_val = f.numerator // f.denominator
        rem = f - floor_val
        if rem < Fraction(1,2):
            return floor_val
        elif rem > Fraction(1,2):
            return floor_val + 1
        else:
            # exactly half, round toward zero
            # floor_val and floor_val+1, pick closer to zero
            candidates = [floor_val, floor_val+1]
            candidates.sort(key=lambda c: (abs(c), c))
            return candidates[0]

    for idx in order:
        t = samples[idx]["time"]
        val = samples[idx]["value"]

        # find latest restart time < t
        cutoff = None
        for r in restarts:
            if r < t:
                if cutoff is None or r > cutoff:
                    cutoff = r

        lower = t - span
        if cutoff is not None and cutoff > lower:
            lower = cutoff

        # window samples: time in [lower, t), i.e. lower <= time < t
        window_indices = []
        for j in range(n):
            if j == idx:
                continue
            jt = samples[j]["time"]
            if lower <= jt < t:
                window_indices.append(j)

        num_samples = len(window_indices)
        missing_count = 0
        values_present = []
        for j in window_indices:
            if is_missing_eff[j]:
                missing_count += 1
            else:
                values_present.append(samples[j]["value"])

        usable = (num_samples >= min_samples) and (missing_count <= max_missing) and (len(values_present) >= 1)

        mean_val = None
        rank_val = None
        flagged = False

        if usable:
            vals = sorted(values_present)
            if len(vals) > trim_over:
                trimmed = vals[1:-1]
            else:
                trimmed = vals
            from fractions import Fraction
            s = sum(trimmed)
            cnt = len(trimmed)
            mean_frac = Fraction(s, cnt)
            mean_val = round_half_to_zero(mean_frac)
            mean_val = int(mean_val)

            if val is not None:
                # rank: among window's non-missing values + own value
                all_vals = values_present + [val]
                all_vals_sorted = sorted(all_vals, reverse=True)
                # rank of val: last position among equal values
                # find count of values >= val -> that's the rank (since equal values share last place)
                count_ge = sum(1 for v in all_vals_sorted if v >= val)
                rank_val = count_ge

                if abs(val - mean_val) >= limit:
                    flagged = True

        if flagged:
            is_missing_eff[idx] = True

        results[idx] = {
            "time": t,
            "samples": num_samples,
            "missing": missing_count,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": flagged
        }

    # output order: by time descending, ties in original order (as appear in samples list)
    output_order = sorted(range(n), key=lambda i: (-samples[i]["time"], i))
    return [results[i] for i in output_order]
