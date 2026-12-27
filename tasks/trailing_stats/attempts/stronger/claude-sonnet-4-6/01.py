def solve(data):
    import math
    
    samples = data["samples"]
    restarts = data["restarts"]
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    indexed_samples = list(enumerate(samples))
    sorted_by_time = sorted(indexed_samples, key=lambda x: x[1]["time"])
    
    flagged_set = set()
    results = [None] * len(samples)
    
    for orig_idx, s in sorted_by_time:
        t = s["time"]
        v = s["value"]
        
        window_start = t - span
        for r in restarts:
            if r < t and r > window_start:
                window_start = r
        
        window_samples = [(j, ws) for j, ws in indexed_samples if window_start <= ws["time"] < t]
        
        num_samples = len(window_samples)
        num_missing = sum(1 for j, ws in window_samples if ws["value"] is None or j in flagged_set)
        num_non_missing = num_samples - num_missing
        
        usable = (num_samples >= min_samples and num_missing <= max_missing and num_non_missing >= 1)
        
        mean_val = None
        rank_val = None
        flagged = False
        
        if usable:
            values = [ws["value"] for j, ws in window_samples if ws["value"] is not None and j not in flagged_set]
            
            vals_for_mean = sorted(values)
            if len(vals_for_mean) > trim_over:
                vals_for_mean = vals_for_mean[1:-1]
            
            # Exact mean using fractions
            from fractions import Fraction
            mean_frac = Fraction(sum(vals_for_mean), len(vals_for_mean))
            
            # Round toward zero on halfway
            floor_val = int(math.floor(mean_frac))
            frac_part = mean_frac - floor_val
            if frac_part > Fraction(1, 2):
                mean_val = floor_val + 1
            elif frac_part == Fraction(1, 2):
                # Round toward zero
                if mean_frac >= 0:
                    mean_val = floor_val
                else:
                    mean_val = floor_val + 1
            else:
                mean_val = floor_val
            
            if v is not None:
                all_values_sorted = sorted(values + [v], reverse=True)
                rank_val = len([x for x in all_values_sorted if x >= v])
                
                if abs(v - mean_val) >= limit:
                    flagged = True
                    flagged_set.add(orig_idx)
        
        results[orig_idx] = {
            "time": t,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": flagged
        }
    
    # Sort by time descending, stable (preserves input order for same time)
    output = list(enumerate(results))
    output.sort(key=lambda x: -x[1]["time"])
    return [r for _, r in output]
