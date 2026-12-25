from math import floor

def solve(data):
    samples = data["samples"]
    restarts = sorted(set(data["restarts"]))
    span = data["span"] + 1  # times are whole seconds, so "> t - span" now takes in the start
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    # Add index to track original order
    indexed_samples = [(i, s) for i, s in enumerate(samples)]
    indexed_samples.sort(key=lambda x: (x[1]["time"], x[0]))
    
    # First pass: identify flagged samples
    flagged = set()
    
    for orig_idx, sample in indexed_samples:
        t = sample["time"]
        value = sample["value"]
        
        # Find most recent restart before or at time t (but not at t for window)
        most_recent_restart = None
        for r in restarts:
            if r < t:
                most_recent_restart = r
            elif r == t:
                most_recent_restart = r
                break
        
        # Build window
        window = []
        for j, (other_idx, other) in enumerate(indexed_samples):
            ot = other["time"]
            if ot < t and ot > t - span:
                if most_recent_restart is None or ot >= most_recent_restart:
                    window.append((other_idx, {**other, "value": None} if other_idx in flagged else other))
        
        num_samples = len(window)
        num_missing = sum(1 for _, s in window if s["value"] is None)
        num_present = num_samples - num_missing
        
        is_usable = num_samples >= min_samples and num_missing <= max_missing and num_present >= 1
        
        if is_usable and value is not None:
            values = [s["value"] for _, s in window if s["value"] is not None]
            values.sort(reverse=True)
            
            if len(values) > trim_over:
                values = values[1:-1]
            
            mean_exact = sum(values) / len(values)
            if mean_exact >= 0:
                mean = -floor(0.5 - mean_exact)
            else:
                mean = floor(mean_exact + 0.5)
            
            if abs(value - mean) >= limit:
                flagged.add(orig_idx)
    
    # Second pass: compute results treating flagged as missing
    results = []
    for orig_idx, sample in indexed_samples:
        t = sample["time"]
        value = sample["value"]
        
        most_recent_restart = None
        for r in restarts:
            if r < t:
                most_recent_restart = r
            elif r == t:
                most_recent_restart = r
                break
        
        window = []
        for j, (other_idx, other) in enumerate(indexed_samples):
            ot = other["time"]
            if ot < t and ot > t - span:
                if most_recent_restart is None or ot >= most_recent_restart:
                    if other_idx not in flagged:
                        window.append((other_idx, other))
        
        num_samples_total = sum(1 for j, (other_idx, other) in enumerate(indexed_samples)
                                if other["time"] < t and other["time"] > t - span and
                                (most_recent_restart is None or other["time"] >= most_recent_restart))
        num_missing = sum(1 for j, (other_idx, other) in enumerate(indexed_samples)
                         if other["time"] < t and other["time"] > t - span and
                         (most_recent_restart is None or other["time"] >= most_recent_restart) and
                         (other["value"] is None or other_idx in flagged))
        
        is_usable = num_samples_total >= min_samples and num_missing <= max_missing and (num_samples_total - num_missing) >= 1
        
        mean = None
        rank = None
        is_flagged = False
        
        if is_usable:
            values = [s["value"] for _, s in window if s["value"] is not None]
            values.sort(reverse=True)
            
            if len(values) > trim_over:
                values = values[1:-1]
            
            mean_exact = sum(values) / len(values)
            if mean_exact >= 0:
                mean = -floor(0.5 - mean_exact)
            else:
                mean = floor(mean_exact + 0.5)
            
            if value is not None:
                all_values = [s["value"] for _, s in window if s["value"] is not None]
                all_values_sorted = sorted(all_values + [value], reverse=True)
                
                for i, v in enumerate(all_values_sorted):
                    if v == value:
                        rank = i + 1
                
                if abs(value - mean) >= limit:
                    is_flagged = True
        
        results.append({
            "time": t,
            "samples": num_samples_total,
            "missing": num_missing,
            "mean": mean,
            "rank": rank,
            "flagged": is_flagged,
            "orig_idx": orig_idx
        })
    
    # Sort by time descending, then by original sample order
    results.sort(key=lambda x: (-x["time"], x["orig_idx"]))
    
    for r in results:
        del r["orig_idx"]
    
    return results
