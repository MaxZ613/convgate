import json
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    samples = data["samples"]
    restarts = set(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    # Sort samples by time, keeping original order for same time
    indexed_samples = [(s["time"], i, s["value"]) for i, s in enumerate(samples)]
    indexed_samples.sort(key=lambda x: (x[0], x[1]))
    
    # Track which samples are flagged
    flagged_set = set()
    results = {}
    
    # Process samples in time order to identify flagged ones
    for sample_idx, (time, orig_idx, value) in enumerate(indexed_samples):
        # Find window: samples from (time - span) to time, excluding samples at time
        window_samples = []
        for other_idx, (other_time, other_orig_idx, other_value) in enumerate(indexed_samples):
            if other_time >= time:
                break
            if other_time > time - span - 1:  # time - span inclusive
                # Check if there's a restart between other_time and time
                restart_between = any(other_time < r <= time for r in restarts)
                if not restart_between:
                    window_samples.append((other_idx, other_value))
        
        # Count missing
        num_missing = sum(1 for _, v in window_samples if v is None)
        num_samples = len(window_samples)
        
        # Check if window is usable
        is_usable = (num_samples >= min_samples and 
                     num_missing <= max_missing and 
                     any(v is not None for _, v in window_samples))
        
        # Calculate mean
        mean_val = None
        if is_usable:
            non_missing = [v for _, v in window_samples if v is not None]
            values_to_avg = non_missing[:]
            
            # Trim if needed
            if len(values_to_avg) > trim_over:
                values_to_avg.sort()
                values_to_avg = values_to_avg[1:-1]
            
            # Calculate mean with proper rounding
            if values_to_avg:
                mean_decimal = Decimal(sum(values_to_avg)) / Decimal(len(values_to_avg))
                mean_val = int(mean_decimal.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        
        # Determine rank and flagged
        rank = None
        is_flagged = False
        
        if value is not None and is_usable:
            # Get all values including window and current
            all_values = [v for _, v in window_samples if v is not None] + [value]
            all_values.sort(reverse=True)
            
            # Find rank (1-indexed, with ties)
            current_rank = 1
            for i, val in enumerate(all_values):
                if val == value:
                    rank = current_rank
                    break
                if i > 0 and all_values[i] != all_values[i-1]:
                    current_rank = i + 1
                else:
                    current_rank = i + 1
            
            # Check if flagged
            if mean_val is not None and abs(value - mean_val) >= limit:
                is_flagged = True
                flagged_set.add((time, orig_idx))
        
        results[(time, orig_idx)] = {
            "time": time,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank,
            "flagged": is_flagged,
            "original_index": orig_idx
        }
    
    # Second pass: recalculate with flagged samples treated as missing
    output = []
    for sample_idx, (time, orig_idx, value) in enumerate(indexed_samples):
        # Find window again, but treat flagged samples as missing
        window_samples = []
        for other_idx, (other_time, other_orig_idx, other_value) in enumerate(indexed_samples):
            if other_time >= time:
                break
            if other_time > time - span - 1:
                restart_between = any(other_time < r <= time for r in restarts)
                if not restart_between:
                    # Check if this sample was flagged
                    if (other_time, other_orig_idx) in flagged_set:
                        window_samples.append((other_idx, None))
                    else:
                        window_samples.append((other_idx, other_value))
        
        num_missing = sum(1 for _, v in window_samples if v is None)
        num_samples = len(window_samples)
        
        is_usable = (num_samples >= min_samples and 
                     num_missing <= max_missing and 
                     any(v is not None for _, v in window_samples))
        
        mean_val = None
        if is_usable:
            non_missing = [v for _, v in window_samples if v is not None]
            values_to_avg = non_missing[:]
            
            if len(values_to_avg) > trim_over:
                values_to_avg.sort()
                values_to_avg = values_to_avg[1:-1]
            
            if values_to_avg:
                mean_decimal = Decimal(sum(values_to_avg)) / Decimal(len(values_to_avg))
                mean_val = int(mean_decimal.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        
        rank = None
        is_flagged = (time, orig_idx) in flagged_set
        
        if value is not None and is_usable:
            all_values = [v for _, v in window_samples if v is not None] + [value]
            all_values.sort(reverse=True)
            
            current_rank = 1
            for i, val in enumerate(all_values):
                if val == value:
                    rank = current_rank
                    break
                if i > 0 and all_values[i] != all_values[i-1]:
                    current_rank = i + 1
                else:
                    current_rank = i + 1
        
        output.append({
            "time": time,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank,
            "flagged": is_flagged
        })
    
    # Sort by time descending, keeping original order for same time
    output.sort(key=lambda x: (-x["time"], [i for i, (t, _, _) in enumerate(indexed_samples) if t == x["time"]].index(
        next(i for i, (t, o, _) in enumerate(indexed_samples) if t == x["time"] and 
            sum(1 for j in range(i) if indexed_samples[j][0] == t) == sum(1 for item in output[:output.index(x)] if item["time"] == t)))))
    
    # Simpler sort
    output.sort(key=lambda x: -x["time"])
    
    return output
