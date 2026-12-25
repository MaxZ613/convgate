import json
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_DOWN

def solve(data):
    samples = data["samples"]
    restarts = data["restarts"]
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    # Sort restarts for quick lookup
    restarts_set = set(restarts)
    restarts_sorted = sorted(restarts)
    
    # Process samples: add index to maintain order for same time
    indexed_samples = [(s, i) for i, s in enumerate(samples)]
    
    # Sort by time (descending), keeping original order for same time
    indexed_samples.sort(key=lambda x: (-x[0]["time"], x[1]))
    
    # Track flagged samples by (time, index)
    flagged_set = set()
    
    # First pass: identify flagged samples
    for sample, orig_idx in reversed(indexed_samples):
        t = sample["time"]
        v = sample["value"]
        
        if v is None:
            continue
        
        # Find window
        window_start = t - span
        restart_before = None
        for r in restarts_sorted:
            if r < t:
                restart_before = r
            else:
                break
        if restart_before is not None:
            window_start = max(window_start, restart_before)
        
        # Collect window samples
        window_samples = []
        for s, idx in indexed_samples:
            st = s["time"]
            if st >= t:  # Exclude samples at time t and after
                continue
            if st < window_start:  # Before window
                continue
            window_samples.append({"value": None} if (st, idx) in flagged_set else s)
        
        # Count missing
        missing_count = sum(1 for s in window_samples if s["value"] is None)
        total_count = len(window_samples)
        
        # Check if usable
        if total_count < min_samples or missing_count > max_missing or total_count - missing_count == 0:
            continue
        
        # Calculate mean
        values = [s["value"] for s in window_samples if s["value"] is not None]
        values_sorted = sorted(values, reverse=True)
        
        if len(values_sorted) > trim_over:
            trimmed = values_sorted[1:-1]
        else:
            trimmed = values_sorted
        
        mean_val = sum(trimmed) / len(trimmed)
        mean_rounded = int(Decimal(str(mean_val)).quantize(Decimal('1'), rounding=ROUND_HALF_DOWN))
        
        # Check if flagged
        if abs(v - mean_rounded) >= limit:
            flagged_set.add((t, orig_idx))
    
    # Second pass: generate output
    result = []
    
    for sample, orig_idx in indexed_samples:
        t = sample["time"]
        v = sample["value"]
        
        # Find window
        window_start = t - span
        restart_before = None
        for r in restarts_sorted:
            if r < t:
                restart_before = r
            else:
                break
        if restart_before is not None:
            window_start = max(window_start, restart_before)
        
        # Collect window samples, treating flagged as missing
        window_samples = []
        for s, idx in indexed_samples:
            st = s["time"]
            if st >= t:
                continue
            if st < window_start:
                continue
            # Treat flagged samples as missing in later windows
            if (st, idx) in flagged_set:
                window_samples.append(None)
            else:
                window_samples.append(s["value"])
        
        missing_count = sum(1 for val in window_samples if val is None)
        total_count = len(window_samples)
        
        # Usable window?
        is_usable = (total_count >= min_samples and 
                     missing_count <= max_missing and 
                     total_count - missing_count > 0)
        
        mean_rounded = None
        if is_usable:
            values = [val for val in window_samples if val is not None]
            values_sorted = sorted(values, reverse=True)
            
            if len(values_sorted) > trim_over:
                trimmed = values_sorted[1:-1]
            else:
                trimmed = values_sorted
            
            mean_val = sum(trimmed) / len(trimmed)
            mean_rounded = int(Decimal(str(mean_val)).quantize(Decimal('1'), rounding=ROUND_HALF_DOWN))
        
        # Rank
        rank = None
        if v is not None and is_usable:
            values = [val for val in window_samples if val is not None]
            values_with_sample = sorted(values + [v], reverse=True)
            
            # Find rank (1-indexed, with ties)
            rank_dict = {}
            current_rank = 1
            for i, val in enumerate(values_with_sample):
                if val not in rank_dict:
                    rank_dict[val] = current_rank
                current_rank = i + 2
            rank = rank_dict[v]
        
        flagged = (t, orig_idx) in flagged_set
        
        result.append({
            "time": t,
            "samples": total_count,
            "missing": missing_count,
            "mean": mean_rounded,
            "rank": rank,
            "flagged": flagged
        })
    
    return result
