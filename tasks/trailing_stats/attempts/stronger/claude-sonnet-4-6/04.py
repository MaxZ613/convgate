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
    
    indexed = [(s["time"], i, s["value"]) for i, s in enumerate(samples_input)]
    time_sorted = sorted(indexed, key=lambda x: x[0])
    
    results = [None] * len(samples_input)
    processed = []  # (time, orig_idx, effective_value)
    
    def round_half_toward_zero(frac):
        # frac is a Fraction
        if frac >= 0:
            f = math.floor(frac)
            remainder = frac - f
            if remainder > Fraction(1, 2):
                return f + 1
            else:
                return f
        else:
            c = math.ceil(frac)
            remainder = c - frac
            if remainder > Fraction(1, 2):
                return c - 1
            else:
                return c
    
    for time, orig_idx, value in time_sorted:
        cutoff_time = time - span
        for r in restarts:
            if r < time and r > cutoff_time:
                cutoff_time = r
        
        window = [(pt, pi, pv) for pt, pi, pv in processed if cutoff_time <= pt < time]
        
        num_samples = len(window)
        non_missing = [pv for pt, pi, pv in window if pv is not None]
        num_missing = num_samples - len(non_missing)
        
        usable = (num_samples >= min_samples and 
                  num_missing <= max_missing and 
                  len(non_missing) >= 1)
        
        mean_val = None
        if usable:
            vals = sorted(non_missing)
            if len(vals) > trim_over:
                vals = vals[1:-1]
            s = sum(vals)
            n = len(vals)
            frac = Fraction(s, n)
            mean_val = round_half_toward_zero(frac)
        
        rank = None
        flagged = False
        effective_value = value
        
        if value is not None and usable:
            all_vals = non_missing + [value]
            rank = sum(1 for v in all_vals if v >= value)
            
            if abs(value - mean_val) >= limit:
                flagged = True
                effective_value = None
        
        results[orig_idx] = {
            "time": time,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank,
            "flagged": flagged
        }
        
        processed.append((time, orig_idx, effective_value))
    
    output_order = sorted(range(len(samples_input)), key=lambda i: (-samples_input[i]["time"], i))
    return [results[i] for i in output_order]
