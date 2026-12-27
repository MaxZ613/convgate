def solve(data):
    samples = data["samples"]
    restarts = data.get("restarts", [])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    n = len(samples)
    # keep original index for stable ordering
    indexed = list(enumerate(samples))
    # sort by time, then by original index for stability
    order = sorted(range(n), key=lambda i: (samples[i]["time"], i))

    flagged = [False] * n
    missing_orig = [samples[i]["value"] is None for i in range(n)]

    results = [None] * n

    for idx in order:
        t = samples[idx]["time"]
        v = samples[idx]["value"]

        # find latest restart < t
        cutoff = None
        for r in restarts:
            if r < t:
                if cutoff is None or r > cutoff:
                    cutoff = r

        lo = t - span
        if cutoff is not None and cutoff > lo:
            lo_bound = cutoff
        else:
            lo_bound = lo

        # window: samples with time in [lo, t), and time >= lo_bound (cut by restart)
        # i.e. time >= max(lo, cutoff) and time < t
        window_lo = max(lo, lo_bound)

        window_indices = []
        for j in range(n):
            if j == idx:
                continue
            tj = samples[j]["time"]
            if window_lo <= tj < t:
                window_indices.append(j)

        count = len(window_indices)
        # determine effective missing status (missing in window counts flagged as missing)
        def is_missing_now(j):
            return missing_orig[j] or flagged[j]

        missing_count = sum(1 for j in window_indices if is_missing_now(j))

        usable = (count >= min_samples) and (missing_count <= max_missing) and (missing_count < count)

        mean_val = None
        rank_val = None
        is_flagged = False

        values_present = []
        if usable:
            for j in window_indices:
                if not is_missing_now(j):
                    values_present.append(samples[j]["value"])

            vals_for_mean = values_present
            if len(vals_for_mean) > trim_over:
                svals = sorted(vals_for_mean)
                # remove one highest and one lowest
                svals = svals[1:-1]
                vals_for_mean = svals

            total = sum(vals_for_mean)
            cnt = len(vals_for_mean)
            # rounding to nearest, half rounds toward zero
            # mean = total / cnt
            if cnt == 0:
                mean_val = None
            else:
                # compute rounded value with half-to-zero rule
                from fractions import Fraction
                frac = Fraction(total, cnt)
                floor_val = frac.numerator // frac.denominator
                rem = frac - floor_val
                # rem in [0,1)
                if rem < Fraction(1,2):
                    mean_val = floor_val
                elif rem > Fraction(1,2):
                    mean_val = floor_val + 1
                else:
                    # exactly half - round toward zero
                    # candidates floor_val and floor_val+1
                    c1 = floor_val
                    c2 = floor_val + 1
                    if abs(c1) <= abs(c2):
                        mean_val = c1
                    else:
                        mean_val = c2

        if usable and v is not None:
            # rank
            all_vals = [v]
            for j in window_indices:
                vj = samples[j]["value"]
                if not is_missing_now(j):
                    all_vals.append(vj)
                else:
                    # missing values don't have a value, excluded from rank calc entirely?
                    pass
            # rank uses sample's own value and values in window including trimmed-out ones
            # "including those that trimming leaves out of the mean" -> all non-missing values in window
            all_vals_sorted = sorted(all_vals, reverse=True)
            # find rank: position where equal values share last place
            # rank of v = count of values >= v (since ties get last position among them)
            rank_val = sum(1 for x in all_vals_sorted if x >= v)

            if mean_val is not None and abs(v - mean_val) >= limit:
                is_flagged = True

        flagged[idx] = is_flagged

        results[idx] = {
            "time": t,
            "samples": count,
            "missing": missing_count,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": is_flagged
        }

    # output ordered by time descending, ties in original input order
    output_order = sorted(range(n), key=lambda i: (-samples[i]["time"], i))
    return [results[i] for i in output_order]
