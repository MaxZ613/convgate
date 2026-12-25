def solve(data):
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    def round_half_to_zero(x):
        if x >= 0:
            if x - int(x) == 0.5:
                return int(x)
            else:
                return round(x)
        else:
            if int(x) - x == 0.5:
                return int(x)
            else:
                return round(x)
    
    # Track which samples are flagged
    flagged_set = set()
    
    # First pass: determine which samples are flagged
    for i, sample in sorted(enumerate(samples), key=lambda pair: pair[1]["time"]):
        time = sample["time"]
        value = sample["value"]
        
        if value is None:
            continue
        
        window_start = time - span
        window_end = time
        
        last_restart = -1
        for restart_time in restarts:
            if restart_time <= time:
                last_restart = restart_time
        
        window_samples = []
        for j, ws in enumerate(samples):
            ws_time = ws["time"]
            if ws_time >= window_start and ws_time < window_end and ws_time >= last_restart:
                window_samples.append((j, ws))
        
        total_samples = len(window_samples)
        window_samples = [(j, {**ws, "value": None} if j in flagged_set else ws) for j, ws in window_samples]
        missing_count = sum(1 for _, ws in window_samples if ws["value"] is None)
        non_missing_count = total_samples - missing_count
        
        if total_samples < min_samples or missing_count > max_missing or non_missing_count == 0:
            continue
        
        values = [ws["value"] for _, ws in window_samples if ws["value"] is not None]
        
        if len(values) > trim_over:
            values_sorted = sorted(values)
            values = values_sorted[1:-1]
        
        mean_val = sum(values) / len(values)
        mean_rounded = round_half_to_zero(mean_val)
        
        if abs(value - mean_rounded) >= limit:
            flagged_set.add(i)
    
    # Second pass: calculate output
    results = []
    for i, sample in enumerate(samples):
        time = sample["time"]
        value = sample["value"]
        
        window_start = time - span
        window_end = time
        
        last_restart = -1
        for restart_time in restarts:
            if restart_time <= time:
                last_restart = restart_time
        
        window_samples = []
        for j, ws in enumerate(samples):
            ws_time = ws["time"]
            if ws_time >= window_start and ws_time < window_end and ws_time >= last_restart:
                window_samples.append((j, ws))
        
        total_samples = len(window_samples)
        missing_count = sum(1 for _, ws in window_samples if ws["value"] is None)
        
        # For usability, count flagged as missing
        effective_missing = sum(1 for j, ws in window_samples if ws["value"] is None or j in flagged_set)
        non_missing_count = total_samples - missing_count
        
        window_usable = (total_samples >= min_samples and 
                        effective_missing <= max_missing and 
                        non_missing_count > 0)
        
        mean_rounded = None
        rank = None
        is_flagged = i in flagged_set
        
        if window_usable:
            values = [ws["value"] for j, ws in window_samples 
                     if ws["value"] is not None and j not in flagged_set]
            
            if len(values) > trim_over:
                values_sorted = sorted(values)
                values = values_sorted[1:-1]
            
            if values:
                mean_val = sum(values) / len(values)
                mean_rounded = round_half_to_zero(mean_val)
                
                if value is not None:
                    all_values = [ws["value"] for j, ws in window_samples if ws["value"] is not None and j not in flagged_set]
                    all_values_sorted = sorted(all_values, reverse=True)
                    
                    rank = len([v for v in all_values_sorted if v >= value]) + 1
        
        results.append({
            "time": time,
            "samples": total_samples,
            "missing": effective_missing,
            "mean": mean_rounded,
            "rank": rank,
            "flagged": is_flagged
        })
    
    results = [results[i] for i in sorted(range(len(samples)), key=lambda i: (-samples[i]["time"], i))]
    
    return results
