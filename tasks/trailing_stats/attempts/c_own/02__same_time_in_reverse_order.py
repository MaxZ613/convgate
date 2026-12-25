def solve(data):
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]
    
    def round_half_to_zero(x):
        import math
        if x >= 0:
            if x - math.floor(x) == 0.5:
                return math.floor(x)
            return round(x)
        else:
            if math.ceil(x) - x == 0.5:
                return math.ceil(x)
            return round(x)
    
    flagged = set()
    
    sorted_indices = sorted(range(len(samples)), key=lambda i: (samples[i]["time"], i))
    results = [None] * len(samples)
    
    for idx in sorted_indices:
        sample = samples[idx]
        time = sample["time"]
        value = sample["value"]
        
        # Find restart before this time
        restart_time = -1
        for r in restarts:
            if r < time:
                restart_time = r
            else:
                break
        
        # Build window
        window_items = []
        for i, s in enumerate(samples):
            if i == idx:
                continue
            s_time = s["time"]
            s_value = s["value"]
            if time - span <= s_time < time and s_time >= restart_time:
                window_items.append((i, s_value))
        
        missing_count = sum(1 for _, v in window_items if v is None or _ in flagged)
        total_count = len(window_items)
        
        is_usable = (total_count >= min_samples and 
                     missing_count <= max_missing and 
                     any(v is not None for _, v in window_items if _ not in flagged))
        
        mean_val = None
        rank_val = None
        is_flagged = False
        
        if is_usable:
            non_missing = [v for i, v in window_items if v is not None and i not in flagged]
            trim_list = non_missing[:]
            
            if len(trim_list) > trim_over:
                trim_list = sorted(trim_list)[1:-1]
            
            if trim_list:
                mean_val = round_half_to_zero(sum(trim_list) / len(trim_list))
            
            if value is not None:
                rank_list = sorted([v for i, v in window_items if v is not None and i not in flagged] + [value], reverse=True)
                rank_val = 0
                for rv in rank_list:
                    if rv < value:
                        break
                    if rv >= value:
                        rank_val += 1
                
                if mean_val is not None and abs(value - mean_val) >= limit:
                    is_flagged = True
                    flagged.add(idx)
        
        results[idx] = {
            "time": time,
            "samples": total_count,
            "missing": missing_count,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": is_flagged
        }
    
    final_order = sorted(range(len(results)), key=lambda i: (-results[i]["time"], -i))
    return [results[i] for i in final_order]
