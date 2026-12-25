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
    
    # First pass: identify all samples and their windows, then determine flags
    # We need to process in time order to know which samples are flagged for later windows
    samples_by_time = defaultdict(list)
    for idx, sample in enumerate(samples):
        samples_by_time[sample["time"]].append((idx, sample))
    
    sorted_times = sorted(samples_by_time.keys())
    
    results = [None] * len(samples)
    
    # Process each sample
    for time_idx, current_time in enumerate(sorted_times):
        for sample_idx, (orig_idx, sample) in enumerate(samples_by_time[current_time]):
            # Find the window for this sample
            window_start = current_time - span
            
            # Find the latest restart before current_time
            latest_restart = -1
            for restart_time in restarts:
                if restart_time < current_time:
                    latest_restart = max(latest_restart, restart_time)
            
            if latest_restart >= 0:
                window_start = max(window_start, latest_restart)
            
            # Collect samples in the window (excluding current sample's time)
            window_samples = []
            for t in sorted_times:
                if window_start <= t < current_time:
                    for s_idx, s in samples_by_time[t]:
                        window_samples.append({"value": None} if (t, s_idx) in flagged_set else s)
            
            # Count samples and missing
            num_samples = len(window_samples)
            num_missing = sum(1 for s in window_samples if s["value"] is None)
            num_non_missing = num_samples - num_missing
            
            # Check if window is usable
            is_usable = (num_samples >= min_samples and 
                        num_missing <= max_missing and 
                        num_non_missing > 0)
            
            mean = None
            rank = None
            is_flagged = False
            
            if is_usable:
                # Calculate mean
                values = [s["value"] for s in window_samples if s["value"] is not None]
                values_for_mean = values[:]
                
                if len(values_for_mean) > trim_over:
                    values_for_mean.sort()
                    values_for_mean = values_for_mean[1:-1]
                
                mean_float = sum(values_for_mean) / len(values_for_mean)
                # Round to nearest, ties go to zero
                if mean_float >= 0:
                    mean = -floor(0.5 - mean_float)
                else:
                    mean = floor(mean_float + 0.5)
                
                # Calculate rank if sample value is not missing
                if sample["value"] is not None:
                    # Build ranking list: sample value + all window values
                    all_values = [sample["value"]] + values
                    all_values.sort(reverse=True)
                    
                    # Assign ranks (1-indexed, ties get highest rank)
                    ranks = {}
                    current_rank = 1
                    for i, v in enumerate(all_values):
                        if v not in ranks:
                            ranks[v] = current_rank
                        current_rank = i + 2
                    
                    rank = ranks[sample["value"]]
                    
                    # Check if flagged
                    if abs(sample["value"] - mean) >= limit:
                        is_flagged = True
                        flagged_set.add((current_time, orig_idx))
            
            results[orig_idx] = {
                "time": current_time,
                "samples": num_samples,
                "missing": num_missing,
                "mean": mean,
                "rank": rank,
                "flagged": is_flagged
            }
    
    # Now we need to recalculate considering flagged samples as missing in later windows
    for time_idx, current_time in enumerate(sorted_times):
        for sample_idx, (orig_idx, sample) in enumerate(samples_by_time[current_time]):
            # Recalculate window with flagged samples treated as missing
            window_start = current_time - span
            
            latest_restart = -1
            for restart_time in restarts:
                if restart_time < current_time:
                    latest_restart = max(latest_restart, restart_time)
            
            if latest_restart >= 0:
                window_start = max(window_start, latest_restart)
            
            window_samples = []
            for t in sorted_times:
                if window_start <= t < current_time:
                    for s_idx, s in samples_by_time[t]:
                        # Treat flagged samples as missing
                        if (t, s_idx) in flagged_set:
                            window_samples.append({"value": None})
                        else:
                            window_samples.append(s)
            
            num_samples = len(window_samples)
            num_missing = sum(1 for s in window_samples if s["value"] is None)
            num_non_missing = num_samples - num_missing
            
            is_usable = (num_samples >= min_samples and 
                        num_missing <= max_missing and 
                        num_non_missing > 0)
            
            mean = None
            rank = None
            is_flagged = False
            
            if is_usable:
                values = [s["value"] for s in window_samples if s["value"] is not None]
                values_for_mean = values[:]
                
                if len(values_for_mean) > trim_over:
                    values_for_mean.sort()
                    values_for_mean = values_for_mean[1:-1]
                
                mean_float = sum(values_for_mean) / len(values_for_mean)
                if mean_float >= 0:
                    mean = -floor(0.5 - mean_float)
                else:
                    mean = floor(mean_float + 0.5)
                
                if sample["value"] is not None:
                    all_values = [sample["value"]] + values
                    all_values.sort(reverse=True)
                    
                    ranks = {}
                    current_rank = 1
                    for i, v in enumerate(all_values):
                        if v not in ranks:
                            ranks[v] = current_rank
                        current_rank = i + 2
                    
                    rank = ranks[sample["value"]]
                    
                    if abs(sample["value"] - mean) >= limit:
                        is_flagged = True
            
            results[orig_idx] = {
                "time": current_time,
                "samples": num_samples,
                "missing": num_missing,
                "mean": mean,
                "rank": rank,
                "flagged": is_flagged
            }
    
    # Sort by time (descending), then by original order
    results_with_idx = [(results[i], i) for i in range(len(results))]
    results_with_idx.sort(key=lambda x: (-samples[x[1]]["time"], x[1]))
    
    return [r[0] for r in results_with_idx]
