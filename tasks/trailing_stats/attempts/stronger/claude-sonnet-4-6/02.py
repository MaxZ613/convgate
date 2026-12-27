def solve(data):
    import math
    from fractions import Fraction
    
    samples_list = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    indexed = list(enumerate(samples_list))
    processing_order = sorted(indexed, key=lambda x: x[1]["time"])
    
    flagged_set = set()
    results = {}
    
    for orig_idx, sample in processing_order:
        t = sample["time"]
        v = sample["value"]
        
        # Most recent restart strictly before t
        cutoff_time = None
        for r in restarts:
            if r < t:
                cutoff_time = r
        
        window_start = t - span
        if cutoff_time is not None:
            window_start = max(window_start, cutoff_time)
        
        window_samples = []
        for oi, s in indexed:
            st = s["time"]
            if window_start <= st < t:
                is_missing = s["value"] is None or oi in flagged_set
                window_samples.append((oi, s, is_missing))
        
        num_samples = len(window_samples)
        num_missing = sum(1 for _, _, m in window_samples if m)
        has_non_missing = any(not m for _, _, m in window_samples)
        
        usable = (num_samples >= min_samples and 
                  num_missing <= max_missing and 
                  has_non_missing)
        
        mean_val = None
        rank_val = None
        is_flagged = False
        
        if usable:
            non_missing_values = [s["value"] for _, s, m in window_samples if not m]
            vals = sorted(non_missing_values)
            if len(vals) > trim_over:
                vals = vals[1:-1]
            
            s_sum = sum(vals)
            n = len(vals)
            exact = Fraction(s_sum, n)
            floored = math.floor(exact)
            frac = exact - floored
            
            if frac == Fraction(1, 2):
                mean_val = floored if s_sum >= 0 else floored + 1
            elif frac > Fraction(1, 2):
                mean_val = floored + 1
            else:
                mean_val = floored
            
            if v is not None:
                all_vals = non_missing_values + [v]
                rank_val = sum(1 for x in all_vals if x >= v)
                
                if abs(v - mean_val) >= limit:
                    is_flagged = True
                    flagged_set.add(orig_idx)
        
        results[orig_idx] = {
            "time": t,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": is_flagged
        }
    
    output_order = sorted(indexed, key=lambda x: (-x[1]["time"], x[0]))
    return [results[oi] for oi, _ in output_order]
