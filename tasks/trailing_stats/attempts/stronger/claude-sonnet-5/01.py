def solve(data):
    samples = data["samples"]
    restarts = data["restarts"]
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    n = len(samples)
    # attach original index for stable output ordering
    indexed = [{"time": s["time"], "value": s["value"], "orig": i} for i, s in enumerate(samples)]

    # Determine effective value for each sample (None if missing OR flagged)
    # We need to process in increasing time order to resolve flags, since window only
    # depends on strictly earlier samples.
    # Sort by time ascending; ties processed in any order (they don't affect each other)
    order = sorted(range(n), key=lambda i: (indexed[i]["time"], indexed[i]["orig"]))

    restarts_sorted = sorted(restarts)

    effective_value = [None] * n  # value to use in later windows (None if missing or flagged)
    result = [None] * n

    times = [indexed[i]["time"] for i in range(n)]
    values = [indexed[i]["value"] for i in range(n)]

    for idx in order:
        t = times[idx]
        # find restart cutoff: latest restart time <= t... actually restart cuts window:
        # window holds no samples taken before a restart that is <= t (restart later than... )
        # "A restart cuts windows short. The window of a sample taken later than a restart holds no samples taken before that restart."
        # So we need the latest restart time r such that r < t (restart earlier than or equal? "taken later than a restart")
        # sample taken later than restart means t > r. Among restarts with r < t, take the largest r.
        # Window lower bound becomes max(t - span, r) where r is largest restart < t
        lower = t - span
        best_r = None
        for r in restarts_sorted:
            if r < t:
                if best_r is None or r > best_r:
                    best_r = r
        if best_r is not None and best_r > lower:
            lower = best_r

        # Collect samples in window: time in [lower, t), excluding same time as t? 
        # "excluding those at t" - window is [t-span, t) with lower bound possibly raised by restart
        # Also restart cut: samples taken before the restart are excluded, restart itself counts as "at" not before
        window_values = []
        window_missing_count = 0
        window_count = 0
        for j in range(n):
            if j == idx:
                continue
            tj = times[j]
            if lower <= tj < t:
                window_count += 1
                # use effective_value if already processed (must be earlier time), else original
                if tj < t:
                    # tj must have been processed already since times[idx]=t is >= tj, 
                    # and all samples with time < t are processed before idx in order (since we sort by time)
                    ev = effective_value[j]
                else:
                    ev = values[j]
                if ev is None:
                    window_missing_count += 1
                else:
                    window_values.append(ev)

        samples_count = window_count
        missing_count = window_missing_count
        usable = (samples_count >= min_samples) and (missing_count <= max_missing) and (len(window_values) >= 1)

        mean_val = None
        rank_val = None
        flagged = False

        if usable:
            vals_for_mean = list(window_values)
            if len(vals_for_mean) > trim_over:
                vals_for_mean.sort()
                vals_for_mean = vals_for_mean[1:-1]
            s = sum(vals_for_mean)
            cnt = len(vals_for_mean)
            # round to nearest, half away... "rounded to the one closer to zero" for halfway
            if cnt == 0:
                mean_val = None
            else:
                # compute mean rounded with half-to-zero
                from fractions import Fraction
                frac = Fraction(s, cnt)
                floor_val = frac.numerator // frac.denominator
                # get integer and remainder
                import math
                q, r = divmod(frac.numerator, frac.denominator)
                # Fraction normalizes denominator positive
                if r == 0:
                    mean_val = q
                else:
                    diff = frac - q
                    if diff * 2 == 1:
                        # exactly half
                        # round to closer to zero
                        if q >= 0:
                            mean_val = q
                        else:
                            mean_val = q + 1
                    elif diff * 2 < 1:
                        mean_val = q
                    else:
                        mean_val = q + 1

            own_val = values[idx]
            if own_val is not None:
                # rank: among window_values plus own value, ordered high to low, ties share last rank
                all_vals = window_values + [own_val]
                sorted_desc = sorted(all_vals, reverse=True)
                # rank of own_val = last position among equals
                # find last index where value == own_val
                last_pos = None
                for pos, v in enumerate(sorted_desc, start=1):
                    if v == own_val:
                        last_pos = pos
                rank_val = last_pos

                if mean_val is not None and abs(own_val - mean_val) >= limit:
                    flagged = True

        result[idx] = {
            "time": t,
            "samples": samples_count,
            "missing": missing_count,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": flagged
        }

        if flagged or values[idx] is None:
            effective_value[idx] = None
        else:
            effective_value[idx] = values[idx]

    # Output ordered by time descending, ties in original order
    out_order = sorted(range(n), key=lambda i: (-times[i], indexed[i]["orig"]))
    return [result[i] for i in out_order]
