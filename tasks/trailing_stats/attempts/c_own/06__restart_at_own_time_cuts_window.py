import json
from collections import defaultdict
from math import floor

def solve(data):
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    # Track which samples are flagged
    flagged_set = set()
    
    # Process samples in time order to determine flags
    sorted_samples = sorted(enumerate(samples), key=lambda x: (x[1]["time"], x[0]))
    
    results = [None] * len(samples)
    
    # First pass: compute initial ranks and flags
    for idx, sample in sorted_samples:
        time = sample["time"]
        value = sample["value"]
        
        # Find window boundaries
        window_start = time - span
        
        # Find the restart that affects this sample
        last_restart = -1
        for restart_time in restarts:
            if restart_time <= time:
                last_restart = restart_time
            else:
                break
        
        # Collect window samples (before this sample's time, after last restart)
        window_samples = []
        for other_idx, other_sample in sorted_samples:
            other_time = other_sample["time"]
            other_value = other_sample["value"]
            
            # Check if in window
            if other_idx != idx and other_time < time and other_time > window_start and other_time >= last_restart:
                # Check if this sample was flagged in its own processing
                is_missing = other_value is None or other_idx in flagged_set
                window_samples.append((other_time, other_value, is_missing))
            elif other_idx != idx and other_time == window_start and other_time >= last_restart:
                is_missing = other_value is None or other_idx in flagged_set
                window_samples.append((other_time, other_value, is_missing))
        
        num_samples = len(window_samples)
        num_missing = sum(1 for _, _, is_missing in window_samples if is_missing)
        num_present = num_samples - num_missing
        
        # Check if window is usable
        is_usable = (num_samples >= min_samples and 
                     num_missing <= max_missing and 
                     num_present >= 1)
        
        mean_val = None
        rank = None
        is_flagged = False
        
        if is_usable:
            # Calculate mean
            values = [v for _, v, is_missing in window_samples if not is_missing]
            if values:
                if len(values) > trim_over:
                    values_sorted = sorted(values)
                    values = values_sorted[1:-1]
                
                mean_float = sum(values) / len(values)
                mean_val = round_half_to_zero(mean_float)
                
                # Calculate rank if sample has a value
                if value is not None:
                    all_values = [v for _, v, is_missing in window_samples if not is_missing] + [value]
                    all_values_sorted = sorted(all_values, reverse=True)
                    
                    rank = 1
                    for i, v in enumerate(all_values_sorted):
                        if v == value:
                            rank = i + 1
                            break
                    
                    # Adjust rank for ties (take last position)
                    for i in range(len(all_values_sorted) - 1, -1, -1):
                        if all_values_sorted[i] == value:
                            rank = i + 1
                            break
                    
                    # Check if flagged
                    if abs(value - mean_val) >= limit:
                        is_flagged = True
                        flagged_set.add(idx)
        
        results[idx] = {
            "time": time,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank,
            "flagged": is_flagged
        }
    
    # Sort by time (latest first), preserving order for same time
    output = []
    for idx in range(len(samples)):
        output.append((samples[idx]["time"], idx, results[idx]))
    
    output.sort(key=lambda x: (-x[0], x[1]))
    
    return [item[2] for item in output]

def round_half_to_zero(x):
    """Round to nearest integer, with ties going toward zero"""
    if x >= 0:
        lower = floor(x)
        if x - lower < 0.5:
            return lower
        elif x - lower > 0.5:
            return lower + 1
        else:  # exactly 0.5
            return lower
    else:
        upper = -floor(-x)
        if upper - x < 0.5:
            return upper
        elif upper - x > 0.5:
            return upper - 1
        else:  # exactly 0.5
            return upper
