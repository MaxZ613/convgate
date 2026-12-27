def solve(data):
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    n = len(samples)
    # original index to preserve order for ties
    indexed = list(enumerate(samples))

    # process in time order, then original order for stability
    order = sorted(range(n), key=lambda i: (samples[i]["time"], i))

    # effective value: None if missing or flagged
    effective_missing = [False] * n  # True if value is None OR flagged
    values = [s["value"] for s in samples]
    for i in range(n):
        if values[i] is None:
            effective_missing[i] = True

    flagged = [False] * n
    result = [None] * n

    def round_half_away_from_zero_to_zero(x):
        # round to nearest, half goes toward zero
        import math
        if x >= 0:
            f = math.floor(x)
            diff = x - f
            if diff > 0.5:
                return f + 1
            elif diff < 0.5:
                return f
            else:
                return f  # halfway, round toward zero means smaller abs value -> f
        else:
            c = math.ceil(x)
            diff = c - x
            if diff > 0.5:
                return c - 1
            elif diff < 0.5:
                return c
            else:
                return c  # halfway, toward zero means larger (less negative) -> c

    for i in order:
        t = samples[i]["time"]
        # find restart cutoff: latest restart time <= t (restart at t doesn't cut this window... 
        # restart counts if it's "earlier than or equal to t"? Let's check: 
        # "A restart cuts windows short. The window of a sample taken later than a restart holds no samples 
        # taken before that restart." "Samples taken at the very time of a restart don't count as taken 
        # before it, and their own windows are not cut by it."
        # So we need restarts with time < t (strictly before t) to potentially cut.
        # Find the largest restart time r such that r < t
        window_start = t - span
        
        # find applicable restart (largest r with r < t)
        best_r = None
        for r in restarts:
            if r < t:
                if best_r is None or r > best_r:
                    best_r = r
        
        effective_start = window_start
        if best_r is not None and best_r > effective_start:
            effective_start = best_r
        
        # gather samples in window: time in [effective_start, t), excluding those with same time as t
        # but also respecting original window bounds [window_start, t)
        # effective_start already incorporates max(window_start, best_r)
        
        window_indices = []
        for j in range(n):
            tj = samples[j]["time"]
            if tj >= effective_start and tj < t:
                window_indices.append(j)
        
        num_samples = len(window_indices)
        num_missing = sum(1 for j in window_indices if effective_missing[j])
        
        non_missing_vals = [values[j] for j in window_indices if not effective_missing[j]]
        
        usable = (num_samples >= min_samples) and (num_missing <= max_missing) and (len(non_missing_vals) >= 1)
        
        mean_val = None
        if usable:
            vals_for_mean = list(non_missing_vals)
            if len(vals_for_mean) > trim_over:
                vals_sorted = sorted(vals_for_mean)
                vals_for_mean = vals_sorted[1:-1]
            s = sum(vals_for_mean)
            cnt = len(vals_for_mean)
            mean_exact = s / cnt
            mean_val = round_half_away_from_zero_to_zero(mean_exact)
        
        rank_val = None
        is_flagged = False
        
        if usable and values[i] is not None:
            # compute rank: among sample's own value and window's values (all of them, including missing? 
            # "values in its window" - presumably the non-missing values plus own value
            # "including those that trimming leaves out of the mean" - so it's non-missing values of window + own value
            all_vals = list(non_missing_vals)
            all_vals.append(values[i])
            all_vals_sorted = sorted(all_vals, reverse=True)
            # find rank: position where ties get last place
            own_val = values[i]
            # count how many values >= own_val... actually rank = last position among those equal
            # Equal values all have the last of the places they take up together
            count_greater_or_equal = sum(1 for v in all_vals_sorted if v >= own_val)
            rank_val = count_greater_or_equal
            
            if mean_val is not None:
                diff = own_val - mean_val
                if diff >= limit or diff <= -limit:
                    is_flagged = True
        
        flagged[i] = is_flagged
        
        result[i] = {
            "time": t,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": is_flagged
        }
        
        if is_flagged:
            effective_missing[i] = True

    # now output sorted by time descending, with original order for ties preserved via stable sort
    output_order = sorted(range(n), key=lambda i: (-samples[i]["time"], i))
    return [result[i] for i in output_order]
