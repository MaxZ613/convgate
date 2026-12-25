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
    
    # Process samples in time order to determine which are flagged
    samples_by_time = defaultdict(list)
    for idx, sample in enumerate(samples):
        samples_by_time[sample["time"]].append(idx)
    
    sorted_times = sorted(samples_by_time.keys())
    
    results = [None] * len(samples)
    
    for time_idx, current_time in enumerate(sorted_times):
        current_indices = samples_by_time[current_time]
        
        for sample_pos, sample_idx in enumerate(current_indices):
            sample = samples[sample_idx]
            value = sample["value"]
            
            # Find the window for this sample
            window_start = current_time - span
            window_end = current_time
            
            # Find the latest restart before this sample's time
            latest_restart = -1
            for restart_time in restarts:
                if restart_time < current_time:
                    latest_restart = restart_time
                else:
                    break
            
            if latest_restart >= 0:
                window_start = max(window_start, latest_restart)
            
            # Collect samples in the window
            window_samples = []
            for idx, s in enumerate(samples):
                s_time = s["time"]
                if window_start <= s_time < window_end:
                    # Check if this sample is flagged already
                    is_missing = s["value"] is None or idx in flagged_set
                    window_samples.append((s["value"], is_missing, idx))
            
            # Count samples and missing
            num_samples = len(window_samples)
            num_missing = sum(1 for _, is_missing, _ in window_samples if is_missing)
            
            # Check if window is usable
            is_usable = (num_samples >= min_samples and 
                        num_missing <= max_missing and 
                        num_missing < num_samples)
            
            mean_val = None
            rank_val = None
            is_flagged = False
            
            if is_usable:
                # Calculate mean
                non_missing_values = [v for v, is_missing, _ in window_samples if not is_missing]
                values_for_mean = non_missing_values[:]
                
                if len(values_for_mean) > trim_over:
                    values_for_mean.sort()
                    values_for_mean = values_for_mean[1:-1]
                
                mean_float = sum(values_for_mean) / len(values_for_mean)
                mean_val = round_half_to_zero(mean_float)
                
                # Calculate rank if value is not missing
                if value is not None:
                    all_values = [v for v, is_missing, _ in window_samples if not is_missing]
                    all_values.append(value)
                    all_values.sort(reverse=True)
                    
                    rank_val = 1
                    for i, v in enumerate(all_values):
                        if i > 0 and all_values[i] < all_values[i-1]:
                            rank_val = i + 1
                        if v == value:
                            rank_val = i + 1
                            break
                    
                    # Check if flagged
                    if abs(value - mean_val) >= limit:
                        is_flagged = True
                        flagged_set.add(sample_idx)
            
            results[sample_idx] = {
                "time": current_time,
                "samples": num_samples,
                "missing": num_missing,
                "mean": mean_val,
                "rank": rank_val,
                "flagged": is_flagged
            }
    
    # Sort by time (latest first), preserving order for same time
    indexed_results = [(samples[i]["time"], i, results[i]) for i in range(len(samples))]
    indexed_results.sort(key=lambda x: (-x[0], x[1]))
    
    return [r[2] for r in indexed_results]

def round_half_to_zero(x):
    if x >= 0:
        return floor(x + 0.5)
    else:
        return -floor(-x + 0.5)
