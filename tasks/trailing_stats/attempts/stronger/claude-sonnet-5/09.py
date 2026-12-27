def solve(data):
    import math

    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    n = len(samples)
    order = sorted(range(n), key=lambda i: samples[i]["time"])

    effective_missing = [None] * n
    effective_value = [None] * n
    results = [None] * n

    def round_half_to_zero(x):
        floor_val = math.floor(x)
        frac = x - floor_val
        if frac < 0.5:
            return floor_val
        elif frac > 0.5:
            return floor_val + 1
        else:
            if x > 0:
                return floor_val
            else:
                return floor_val + 1

    for idx in order:
        t = samples[idx]["time"]
        orig_val = samples[idx]["value"]

        latest_restart = None
        for r in restarts:
            if r < t:
                if latest_restart is None or r > latest_restart:
                    latest_restart = r

        lower = t - span
        if latest_restart is not None and latest_restart > lower:
            lower = latest_restart

        window_indices = []
        for j in range(n):
            tj = samples[j]["time"]
            if lower <= tj < t:
                window_indices.append(j)

        num_samples = len(window_indices)
        num_missing = 0
        values_in_window = []
        for j in window_indices:
            if effective_missing[j]:
                num_missing += 1
            else:
                values_in_window.append(effective_value[j])

        usable = (num_samples >= min_samples) and (num_missing <= max_missing) and (len(values_in_window) >= 1)

        mean_val = None
        if usable:
            vals_sorted = sorted(values_in_window)
            if len(vals_sorted) > trim_over:
                trimmed = vals_sorted[1:-1]
            else:
                trimmed = vals_sorted
            s = sum(trimmed)
            cnt = len(trimmed)
            mean_frac = s / cnt
            mean_val = round_half_to_zero(mean_frac)

        rank = None
        is_missing_this = (orig_val is None)
        flagged = False

        if (not is_missing_this) and usable:
            all_vals = values_in_window + [orig_val]
            count_greater = sum(1 for v in all_vals if v > orig_val)
            count_equal = sum(1 for v in all_vals if v == orig_val)
            rank = count_greater + count_equal

            if mean_val is not None:
                diff = orig_val - mean_val
                if diff >= limit or diff <= -limit:
                    flagged = True

        effective_missing[idx] = is_missing_this or flagged
        effective_value[idx] = orig_val if not (is_missing_this or flagged) else None

        results[idx] = {
            "time": t,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank,
            "flagged": flagged
        }

    out_order = sorted(range(n), key=lambda i: -samples[i]["time"])

    return [results[i] for i in out_order]
