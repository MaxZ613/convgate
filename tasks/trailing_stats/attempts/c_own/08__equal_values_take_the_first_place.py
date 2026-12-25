from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_DOWN

def solve(data):
    samples = data["samples"]
    restarts = sorted(set(data["restarts"]))
    span = data["span"] + 1  # times are whole seconds, so "> t - span" now takes in the start
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    # Index samples with original position
    indexed_samples = [(s, i) for i, s in enumerate(samples)]
    sorted_samples = sorted(indexed_samples, key=lambda x: (x[0]["time"], x[1]))
    
    flagged = set()
    results = [None] * len(samples)
    
    # First pass to identify flagged samples
    for sample, orig_idx in sorted_samples:
        time = sample["time"]
        value = sample["value"]
        
        last_restart = max([r for r in restarts if r < time], default=-float('inf'))
        window_start = max(time - span, last_restart)
        
        window_items = [(s, i) for s, i in sorted_samples 
                       if window_start < s["time"] < time or time - span < s["time"] == last_restart]
        
        window_values = [None if (i, s["time"]) in flagged else s["value"] for s, i in window_items]
        non_missing = [v for v in window_values if v is not None]
        
        is_usable = (len(window_items) >= min_samples and 
                    sum(1 for v in window_values if v is None) <= max_missing and
                    len(non_missing) > 0)
        
        if is_usable and value is not None:
            vals = sorted(non_missing)
            if len(vals) > trim_over:
                vals = vals[1:-1]
            mean = int((Decimal(sum(vals)) / Decimal(len(vals)))
                      .quantize(Decimal('1'), rounding=ROUND_HALF_DOWN))
            
            if abs(value - mean) >= limit:
                flagged.add((orig_idx, time))
    
    # Second pass with flagged samples treated as missing
    for sample, orig_idx in sorted_samples:
        time = sample["time"]
        value = sample["value"]
        
        last_restart = max([r for r in restarts if r < time], default=-float('inf'))
        window_start = max(time - span, last_restart)
        
        window_items = [(s, i) for s, i in sorted_samples 
                       if window_start < s["time"] < time or time - span < s["time"] == last_restart]
        
        window_values = []
        for s, i in window_items:
            if (i, s["time"]) in flagged:
                window_values.append(None)
            else:
                window_values.append(s["value"])
        
        non_missing = [v for v in window_values if v is not None]
        missing_count = sum(1 for v in window_values if v is None)
        
        is_usable = (len(window_items) >= min_samples and 
                    missing_count <= max_missing and
                    len(non_missing) > 0)
        
        mean_result = None
        rank_result = None
        
        if is_usable:
            vals = sorted(non_missing)
            if len(vals) > trim_over:
                vals = vals[1:-1]
            mean_result = int((Decimal(sum(vals)) / Decimal(len(vals)))
                             .quantize(Decimal('1'), rounding=ROUND_HALF_DOWN))
        
        if is_usable and value is not None:
            all_sorted = sorted(non_missing, reverse=True)
            rank_result = 1
            for v in all_sorted:
                if v > value:
                    rank_result += 1
                else:
                    break
        
        results[orig_idx] = {
            "time": time,
            "samples": len(window_items),
            "missing": missing_count,
            "mean": mean_result,
            "rank": rank_result,
            "flagged": (orig_idx, time) in flagged
        }
    
    # Sort by time descending, preserve order for same time
    final = sorted(range(len(results)), 
                  key=lambda i: (-samples[i]["time"], i))
    
    return [results[i] for i in final]
