import json

def solve(data):
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    n = len(samples)
    # indices sorted by time, stable (original order for ties)
    order = sorted(range(n), key=lambda i: samples[i]["time"])

    # is_missing and value per original index; flagged status computed in time order
    is_missing = [samples[i]["value"] is None for i in range(n)]
    value = [samples[i]["value"] for i in range(n)]
    flagged = [False] * n

    results = [None] * n

    def round_half_away_from_zero(x):
        # x is a fraction; round to nearest, ties away... but spec says ties to closer to zero
        # "If it is exactly halfway between two whole numbers, it is rounded to the one closer to zero."
        import math
        floor_v = math.floor(x)
        diff = x - floor_v
        if diff < 0.5:
            return floor_v
        elif diff > 0.5:
            return floor_v + 1
        else:
            # halfway, choose closer to zero
            # floor_v and floor_v+1 are the two candidates
            a, b = floor_v, floor_v + 1
            if abs(a) < abs(b):
                return a
            else:
                return b

    for idx in order:
        t = samples[idx]["time"]
        # find restarts that are < t (strictly before, since restart at t doesn't cut own window... 
        # but this is about samples taken AT this restart time not counting as before)
        # restart cuts window: later sample's window holds no samples before that restart
        # find the largest restart time r such that r < t? Actually need: window of sample at t
        # holds samples from t-span to t, but if there's a restart r with t-span <= r < t... 
        # actually restart cuts regardless of being in [t-span,t) or not - if restart < t, 
        # window can't include samples before restart. We need the latest restart time < t.
        
        latest_restart = None
        for r in restarts:
            if r < t:
                if latest_restart is None or r > latest_restart:
                    latest_restart = r

        lower = t - span
        if latest_restart is not None and latest_restart > lower:
            lower = latest_restart

        # window holds samples with time in [lower, t), excluding this sample itself (and same time ones)
        window_indices = []
        for j in range(n):
            if j == idx:
                continue
            tj = samples[j]["time"]
            if lower <= tj < t:
                window_indices.append(j)

        count = len(window_indices)
        missing_count = 0
        values_in_window = []
        for j in window_indices:
            # use flagged status: a flagged sample counts as missing
            if is_missing[j] or flagged[j]:
                missing_count += 1
            else:
                values_in_window.append(value[j])

        usable = (count >= min_samples) and (missing_count <= max_missing) and (len(values_in_window) >= 1)

        mean_val = None
        rank_val = None
        is_flagged = False

        if usable:
            vals_sorted = sorted(values_in_window)
            use_vals = vals_sorted
            if len(vals_sorted) > trim_over:
                use_vals = vals_sorted[1:-1]
            s = sum(use_vals)
            cnt = len(use_vals)
            if cnt > 0:
                frac = s / cnt
                mean_val = round_half_away_from_zero(frac)
            else:
                mean_val = None

        own_missing = is_missing[idx] or flagged[idx] if False else is_missing[idx]
        # Note: "flagged" status of the sample itself doesn't matter for its OWN value being missing or not
        # The flagged status only affects how it's counted in OTHER windows (later samples)
        
        has_rank = (not is_missing[idx]) and usable

        if has_rank:
            own_val = value[idx]
            all_vals = values_in_window + [own_val]
            # also need values that were trimmed out - rank includes ALL values in window (not trimmed)
            # "including those that trimming leaves out of the mean"
            all_vals_sorted_desc = sorted(all_vals, reverse=True)
            # find rank of own_val
            # equal values share the last place
            rank = 1
            for v in all_vals_sorted_desc:
                if v > own_val:
                    rank += 1
            rank_val = rank

            if mean_val is not None:
                if abs(own_val - mean_val) >= limit:
                    is_flagged = True

        flagged[idx] = is_flagged

        results[idx] = {
            "time": t,
            "samples": count,
            "missing": missing_count,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": is_flagged
        }

    # output ordered by time, latest first; ties in original appearance order
    out_order = sorted(range(n), key=lambda i: (-samples[i]["time"], i))
    return [results[i] for i in out_order]
