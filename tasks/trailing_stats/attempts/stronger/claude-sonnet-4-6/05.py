def solve(data):
    import math
    
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    # Index samples: keep original index for stable ordering
    indexed = [(s["time"], i, s["value"]) for i, s in enumerate(samples)]
    # Sort by time for processing order; ties keep original order
    processing_order = sorted(range(len(indexed)), key=lambda i: (indexed[i][0], i))
    
    flagged = [False] * len(samples)
    results = [None] * len(samples)
    
    def round_half_toward_zero(x):
        # Round to nearest int, half toward zero
        if x >= 0:
            return math.floor(x + 0.5)
        else:
            return math.ceil(x - 0.5)
    
    for idx in processing_order:
        t, orig_i, value = indexed[idx]
        
        # Find the most recent restart strictly before t
        cutoff_time = None
        for r in restarts:
            if r < t:
                if cutoff_time is None or r > cutoff_time:
                    cutoff_time = r
        
        # Window: samples with time in [t-span, t), not before cutoff_time
        window_start = t - span
        if cutoff_time is not None:
            window_start = max(window_start, cutoff_time)
        
        # Collect window samples (processed before in time order, but we need all with time < t)
        window = []
        for jdx in range(len(indexed)):
            jt, jorig, jval = indexed[jdx]
            if jt < t and jt >= window_start:
                # This sample is in the window
                # Is it missing? Original missing OR flagged
                is_missing = (jval is None) or flagged[jdx]
                window.append((jval, is_missing))
        
        num_samples = len(window)
        num_missing = sum(1 for _, m in window if m)
        
        # Check usability
        has_non_missing = any(not m for _, m in window)
        usable = (num_samples >= min_samples and 
                  num_missing <= max_missing and 
                  has_non_missing)
        
        mean_val = None
        rank_val = None
        is_flagged = False
        
        if usable:
            non_missing_values = sorted([v for v, m in window if not m])
            vals = non_missing_values
            if len(vals) > trim_over:
                trimmed = vals[1:-1]
            else:
                trimmed = vals
            mean_exact = sum(trimmed) / len(trimmed)
            mean_val = round_half_toward_zero(mean_exact)
            
            if value is not None:
                # Compute rank: all non-missing values in window + sample's value
                all_vals = [v for v, m in window if not m] + [value]
                all_vals_sorted = sorted(all_vals, reverse=True)
                # Rank: equal values get last place they occupy
                rank_val = 0
                for place, v in enumerate(all_vals_sorted, 1):
                    if v == value:
                        rank_val = place
                # rank_val is now the last place where value appears
                
                if abs(value - mean_val) >= limit:
                    is_flagged = True
        
        flagged[idx] = is_flagged
        results[orig_i] = {
            "time": t,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": is_flagged
        }
    
    # Output ordered by time latest first, ties in original sample order
    output_order = sorted(range(len(samples)), key=lambda i: (-samples[i]["time"], i))
    return [results[i] for i in output_order]
