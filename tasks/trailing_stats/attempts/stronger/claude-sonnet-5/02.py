def solve(data):
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    n = len(samples)
    # order: original index, for stable same-time ordering in output we need original appearance order
    # process in increasing time order, stable by original index for ties (doesn't matter for computation correctness,
    # but windows exclude same-time samples anyway)
    indices = sorted(range(n), key=lambda i: samples[i]["time"])

    effective_value = [None] * n  # value to use when this sample is "missing" or not, after flag determination
    is_missing_effective = [False] * n  # true if original missing OR flagged
    orig_value = [samples[i]["value"] for i in range(n)]
    orig_missing = [v is None for v in orig_value]

    result = [None] * n

    # We need, for window queries, access to samples with time < t (or >= cutoff from restart), 
    # with their effective missing/value status at the time of processing (only earlier-time samples matter,
    # and processing order is by time so those are already finalized)

    for idx in indices:
        t = samples[idx]["time"]
        v = orig_value[idx]

        lower = t - span
        # find restart cutoff: latest restart r with lower <= r < t (r strictly less than t, restarts at or after t don't apply,
        # restarts at exactly t don't count as "before" so don't cut; but window upper bound is t exclusive anyway)
        # per spec: window holds samples from t-span up to t, excluding t itself.
        # A restart cuts window short: window holds no samples taken before the restart, if restart < t (sample taken later than restart)
        # restart == t: doesn't cut (sample at time of restart's own window not cut, but also for THIS sample if restart==t, 
        # "taken later than a restart" - is t later than restart r=t? No, not later, equal. So doesn't cut.
        cutoff = lower
        for r in restarts:
            if lower <= r < t:
                if r > cutoff:
                    cutoff = r
        # window includes samples with time in [cutoff, t), but if restart applied, 
        # "holds no samples taken before that restart" - samples at time == r are taken at restart, not before, so they count
        # cutoff is a restart time r (if applicable) meaning we exclude times < r, include times >= r
        # if no restart applicable, cutoff = lower, include times >= lower (t-span), which matches "from t-span up to t including t-span"
        
        window_members = []
        for j in range(n):
            if j == idx:
                continue
            tj = samples[j]["time"]
            if cutoff <= tj < t:
                window_members.append(j)
        
        cnt = len(window_members)
        missing_cnt = 0
        values_list = []
        for j in window_members:
            if is_missing_effective[j]:
                missing_cnt += 1
            else:
                values_list.append(effective_value[j])
        
        usable = (cnt >= min_samples) and (missing_cnt <= max_missing) and (len(values_list) >= 1)
        
        mean_val = None
        rank_val = None
        flagged = False
        
        if usable:
            vals_for_mean = list(values_list)
            if len(vals_for_mean) > trim_over:
                vals_for_mean_sorted = sorted(vals_for_mean)
                # remove one highest and one lowest
                vals_for_mean_sorted = vals_for_mean_sorted[1:-1]
                trimmed_vals = vals_for_mean_sorted
            else:
                trimmed_vals = vals_for_mean
            
            total = sum(trimmed_vals)
            count = len(trimmed_vals)
            # rounding: round half to nearest, ties toward zero
            # compute using Fraction-like approach with integers
            from fractions import Fraction
            frac = Fraction(total, count)
            # round half towards zero
            floor_val = frac.numerator // frac.denominator
            # get fractional part
            diff = frac - floor_val
            if diff < Fraction(1,2):
                mean_val = floor_val
            elif diff > Fraction(1,2):
                mean_val = floor_val + 1
            else:
                # exactly half, round towards zero
                if floor_val >= 0:
                    mean_val = floor_val
                else:
                    mean_val = floor_val + 1
            
            if v is not None:
                # rank: among window values (including trimmed-out ones, i.e. all values_list) plus own value
                all_vals = values_list + [v]
                sorted_desc = sorted(all_vals, reverse=True)
                # rank of v: position where equal values share last place
                # find rank: count of values >= v gives the "last place" among equals (since equal share last of their places)
                count_ge = sum(1 for x in all_vals_copy if x >= v) if False else None
                # correct approach:
                cnt_strictly_greater_or_equal = sum(1 for x in all_vals if x >= v)
                rank_val = cnt_strictly_greater_or_equal
                
                if abs(v - mean_val) >= limit:
                    flagged = True
        
        is_missing_effective[idx] = orig_missing[idx] or flagged
        effective_value[idx] = v if not flagged else None
        if orig_missing[idx]:
            effective_value[idx] = None
        
        result[idx] = {
            "time": t,
            "samples": cnt,
            "missing": missing_cnt,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": flagged
        }

    # order output by time descending, ties in original appearance order
    output_order = sorted(range(n), key=lambda i: (-samples[i]["time"], i))
    return [result[i] for i in output_order]
