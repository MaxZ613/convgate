import json
from typing import Any

def solve(data: dict[str, Any]) -> list[dict[str, Any]]:
    samples = data["samples"]
    restarts = sorted(set(data["restarts"]))
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    # Track which samples are flagged
    flagged_set = set()
    
    # Process samples in time order to determine which are flagged
    samples_by_time = {}
    for idx, sample in enumerate(samples):
        t = sample["time"]
        if t not in samples_by_time:
            samples_by_time[t] = []
        samples_by_time[t].append((idx, sample))
    
    sorted_times = sorted(samples_by_time.keys())
    
    for time_idx, current_time in enumerate(sorted_times):
        for sample_idx, (orig_idx, sample) in enumerate(samples_by_time[current_time]):
            value = sample["value"]
            
            # Find the window for this sample
            # Window is from (current_time - span) to current_time, excluding current_time
            window_start = current_time - span
            
            # Find the most recent restart before current_time
            last_restart = -1
            for restart_time in restarts:
                if restart_time < current_time:
                    last_restart = restart_time
                else:
                    break
            
            window_start = max(window_start, last_restart)
            
            # Collect samples in the window
            window_samples = []
            for prev_time in sorted_times:
                if window_start <= prev_time < current_time:
                    for prev_idx, (prev_orig_idx, prev_sample) in enumerate(samples_by_time[prev_time]):
                        window_samples.append((prev_orig_idx, {**prev_sample, "value": None} if prev_orig_idx in flagged_set else prev_sample))
            
            # Count missing and non-missing in window
            total_in_window = len(window_samples)
            missing_count = sum(1 for _, s in window_samples if s["value"] is None)
            non_missing_count = total_in_window - missing_count
            
            # Check if window is usable
            is_usable = (total_in_window >= min_samples and 
                        missing_count <= max_missing and 
                        non_missing_count > 0)
            
            # Calculate mean if usable
            mean_val = None
            if is_usable:
                values = [s["value"] for _, s in window_samples if s["value"] is not None]
                values.sort(reverse=True)
                
                if len(values) > trim_over:
                    values = values[1:-1]  # Remove highest and lowest
                
                if values:
                    mean_float = sum(values) / len(values)
                    # Round to nearest, ties to zero
                    if mean_float >= 0:
                        mean_val = int(mean_float + 0.5)
                    else:
                        mean_val = int(mean_float - 0.5) if mean_float != int(mean_float) - 0.5 else int(mean_float)
                    
                    # Proper banker's rounding towards zero
                    frac = mean_float - int(mean_float)
                    if frac == 0.5:
                        mean_val = int(mean_float)
                    elif frac == -0.5:
                        mean_val = int(mean_float)
                    else:
                        mean_val = round(mean_float)
            
            # Calculate rank if value is not missing and window is usable
            rank = None
            if value is not None and is_usable:
                values = [s["value"] for _, s in window_samples if s["value"] is not None]
                values.append(value)
                values.sort(reverse=True)
                
                # Count equal values at sample's value position
                for i, v in enumerate(values):
                    if v == value:
                        rank = i + 1
                        break
                
                # Adjust for ties (all equal values get the last rank)
                for i in range(len(values) - 1):
                    if values[i] == values[i + 1] and values[i] == value:
                        rank = i + 2
                    elif values[i] != values[i + 1] and values[i] == value:
                        rank = i + 1
                        break
            
            # Check if flagged
            is_flagged = False
            if rank is not None and mean_val is not None:
                if abs(value - mean_val) >= limit:
                    is_flagged = True
                    flagged_set.add(orig_idx)
    
    # Build output with flagged information
    result = []
    for idx, sample in enumerate(samples):
        t = sample["time"]
        value = sample["value"]
        
        # Recompute window info
        window_start = t - span
        last_restart = -1
        for restart_time in restarts:
            if restart_time < t:
                last_restart = restart_time
            else:
                break
        window_start = max(window_start, last_restart)
        
        window_samples = []
        for other_idx, other in enumerate(samples):
            if window_start <= other["time"] < t:
                # Check if this sample is flagged
                if other_idx in flagged_set:
                    window_samples.append((other_idx, {**other, "value": None}))
                else:
                    window_samples.append((other_idx, other))
        
        total_in_window = len(window_samples)
        missing_count = sum(1 for _, s in window_samples if s["value"] is None)
        non_missing_count = total_in_window - missing_count
        
        is_usable = (total_in_window >= min_samples and 
                    missing_count <= max_missing and 
                    non_missing_count > 0)
        
        mean_val = None
        if is_usable:
            values = [s["value"] for _, s in window_samples if s["value"] is not None]
            values.sort(reverse=True)
            if len(values) > trim_over:
                values = values[1:-1]
            if values:
                mean_float = sum(values) / len(values)
                frac = mean_float - int(mean_float)
                if frac == 0.5:
                    mean_val = int(mean_float)
                elif frac == -0.5:
                    mean_val = int(mean_float)
                else:
                    mean_val = round(mean_float)
        
        rank = None
        if value is not None and is_usable:
            values = [s["value"] for _, s in window_samples if s["value"] is not None]
            values.append(value)
            values.sort(reverse=True)
            for i, v in enumerate(values):
                if v == value:
                    rank = i + 1
                    break
        
        is_flagged = idx in flagged_set
        
        result.append({
            "time": t,
            "samples": total_in_window,
            "missing": missing_count,
            "mean": mean_val,
            "rank": rank,
            "flagged": is_flagged
        })
    
    # Sort by time descending, keeping original order for same time
    result.sort(key=lambda x: -x["time"])
    
    return result
