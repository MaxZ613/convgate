def solve(data):
    from fractions import Fraction
    import math
    
    samples_input = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    n = len(samples_input)
    # (time, original_index, value)
    indexed = [(s["time"], i, s["value"]) for i, s in enumerate(samples_input)]
    
    # Process in time order (ties broken by original index)
    processing_order = sorted(range(n), key=lambda i: (indexed[i][0], i))
    
    results = [None] * n
    flagged_set = set()  # original indices of flagged samples
    
    for proc_idx in processing_order:
        t, orig_idx, value = indexed[proc_idx]
        
        # Determine window cutoff
        cutoff_time = t - span
        
        # Find most recent restart strictly before t
        for r in restarts:
            if r < t and r > cutoff_time:
                cutoff_time = r
        
        # Collect window: samples with time in [cutoff_time, t)
        window = []
        for other_idx in range(n):
            ot, o_orig_idx, o_value = indexed[other_idx]
            if cutoff_time <= ot < t:
                is_missing = (o_value is None) or (o_orig_idx in flagged_set)
                window.append((o_value, is_missing))
        
        num_samples = len(window)
        num_missing = sum(1 for _, m in window if m)
        non_missing_values = [v for v, m in window if not m]
        
        usable = (num_samples >= min_samples and
                  num_missing <= max_missing and
                  len(non_missing_values) >= 1)
        
        mean_val = None
        rank_val = None
        flagged = False
        
        if usable:
            vals = sorted(non_missing_values)
            compute_vals = vals[1:-1] if len(vals) > trim_over else vals
            
            exact = Fraction(sum(compute_vals), len(compute_vals))
            # Round half toward zero
            if exact >= 0:
                mean_val = int(math.floor(exact + Fraction(1, 2)))
            else:
                mean_val = int(math.ceil(exact - Fraction(1, 2)))
            
            if value is not None:
                # Rank among window non-missing values + this value
                all_vals = non_missing_values + [value]
                all_vals_sorted = sorted(all_vals, reverse=True)
                rank_val = sum(1 for v in all_vals_sorted if v >= value)
                
                if abs(value - mean_val) >= limit:
                    flagged = True
        
        if flagged:
            flagged_set.add(orig_idx)
        
        results[orig_idx] = {
            "time": t,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": flagged
        }
    
    # Output: ordered by time latest first, ties in original order
    output_order = sorted(range(n), key=lambda i: (-indexed[i][0], i))
    return [results[i] for i in output_order]
