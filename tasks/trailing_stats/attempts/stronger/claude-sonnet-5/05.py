def solve(data):
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    n = len(samples)
    # original index to preserve stable order for same-time samples
    indexed = list(enumerate(samples))
    # sort by time, then by original index (appearance order)
    order = sorted(range(n), key=lambda i: (samples[i]["time"], i))
    
    # effective value: None if missing or flagged, else value
    # we need to process in time order, and for each sample determine window based on
    # effective values of earlier (in time order, with same time excluded) samples
    
    def round_half_to_zero(x):
        # x is a fraction (numerator, denominator) or float
        # round to nearest integer, ties go toward zero
        import math
        if x >= 0:
            f = math.floor(x)
            r = x - f
            if r > 0.5:
                return f + 1
            elif r < 0.5:
                return f
            else:
                return f  # tie, round toward zero means smaller magnitude -> floor when positive
        else:
            c = math.ceil(x)
            r = c - x
            if r > 0.5:
                return c - 1
            elif r < 0.5:
                return c
            else:
                return c  # tie, round toward zero means larger value (closer to zero) -> ceil
    
    results = {}  # original index -> dict with computed fields
    flagged = [False] * n
    effective_value = [None] * n  # None means missing (either originally missing or flagged)
    
    for i in range(n):
        if samples[i]["value"] is None:
            effective_value[i] = None
        else:
            effective_value[i] = samples[i]["value"]  # will be set to None later if flagged
    
    # process in time order
    for pos, idx in enumerate(order):
        t = samples[idx]["time"]
        val = samples[idx]["value"]
        
        # find most recent restart strictly before t (restart time < t)
        # restarts at or after t don't cut (only restarts < t matter, and only if window later than restart)
        last_restart = None
        for r in restarts:
            if r < t:
                if last_restart is None or r > last_restart:
                    last_restart = r
        
        window_start = t - span
        if last_restart is not None and last_restart > window_start:
            window_start = last_restart
        
        # collect samples in window: time in [window_start, t), and time < t strictly (exclude same time)
        # also must respect restart cut: samples taken before last_restart are excluded
        # window_start already accounts for restart via max, and window holds [window_start, t)
        # but need samples with time >= window_start and time < t
        window_indices = []
        for j in range(n):
            tj = samples[j]["time"]
            if window_start <= tj < t:
                window_indices.append(j)
        
        num_samples = len(window_indices)
        num_missing = 0
        values_in_window = []
        for j in window_indices:
            ev = effective_value[j]
            if ev is None:
                num_missing += 1
            else:
                values_in_window.append(ev)
        
        usable = (num_samples >= min_samples) and (num_missing <= max_missing) and (len(values_in_window) >= 1)
        
        mean_val = None
        rank_val = None
        is_flagged = False
        
        if usable:
            vals = sorted(values_in_window)
            if len(vals) > trim_over:
                trimmed = vals[1:-1] if len(vals) > 2 else vals
                # remove one highest and one lowest
                trimmed = vals[1:-1]
            else:
                trimmed = vals
            
            total = sum(trimmed)
            count = len(trimmed)
            from fractions import Fraction
            frac = Fraction(total, count)
            mean_val = round_half_to_zero(frac)
            
            if val is not None:
                # compute rank: combine sample's own value with window values (including trimmed out ones)
                all_vals = values_in_window + [val]
                all_sorted = sorted(all_vals, reverse=True)
                # find rank of val: last position among equal values
                # rank is 1-based, equal values get the last rank among them
                # find index of val's group
                rank_val = None
                for k in range(len(all_sorted) - 1, -1, -1):
                    if all_sorted[k] == val:
                        rank_val = k + 1
                        break
                
                if abs(val - mean_val) >= limit:
                    is_flagged = True
        
        if is_flagged:
            flagged[idx] = True
            effective_value[idx] = None
        
        results[idx] = {
            "time": t,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": is_flagged
        }
    
    # output order: latest first, same time in order of appearance in samples
    output_order = sorted(range(n), key=lambda i: (-samples[i]["time"], i))
    
    return [results[i] for i in output_order]
