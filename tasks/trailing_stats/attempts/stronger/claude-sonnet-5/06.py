import json
from statistics import mean as _mean

def solve(data):
    samples = data["samples"]
    restarts = data["restarts"]
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    n = len(samples)
    # attach original index
    idxed = [(i, s["time"], s["value"]) for i, s in enumerate(samples)]

    # process in time order (ties broken by original index for determinism;
    # doesn't affect correctness since windows exclude same-time samples)
    order = sorted(range(n), key=lambda i: (samples[i]["time"], i))

    sorted_restarts = sorted(restarts)

    flagged = [False] * n
    is_missing_val = [samples[i]["value"] is None for i in range(n)]

    result = [None] * n

    def round_half_away_from_zero(x):
        # x is a float; round half to the one closer to zero
        if x >= 0:
            f = int(x)
            frac = x - f
            if frac > 0.5:
                return f + 1
            elif frac == 0.5:
                return f  # closer to zero
            else:
                return f
        else:
            f = int(x)  # truncation towards zero for negative in python int()
            frac = x - f  # this is <=0
            if frac < -0.5:
                return f - 1
            elif frac == -0.5:
                return f
            else:
                return f

    for i in order:
        t = samples[i]["time"]
        val = samples[i]["value"]

        # find latest restart strictly less than t... but restart at time t doesn't cut its own window? 
        # Actually: "A restart cuts windows short. The window of a sample taken later than a restart holds no 
        # samples taken before that restart." Restart at time t itself: "Samples taken at the very time of a 
        # restart don't count as taken before it, and their own windows are not cut by it."
        # So for a sample at time t, we need to find restarts with time < t (strictly before t, since if restart 
        # time == t, it doesn't cut this sample's own window... wait it says "their own windows are not cut by it"
        # referring to samples AT that restart time, meaning if sample time == restart time, that restart doesn't 
        # cut this window. But other restarts before could still matter)
        # We need the latest restart with restart_time < t (strict), and window lower bound = max(t-span, restart_time)
        
        lower_bound = t - span
        for r in sorted_restarts:
            if r < t and r > lower_bound:
                lower_bound = r
            elif r < t and r == lower_bound:
                # restart exactly at lower_bound, still should cut (window includes lower_bound normally,
                # but restart cuts so samples before restart excluded; samples at restart time are fine)
                lower_bound = r

        # window holds samples with time in [lower_bound, t), excluding samples with time == t (same time excluded)
        # but we also need to make sure the restart cut uses strict less-than for restart vs t
        # Let's redo more carefully: find max restart r such that r < t, and set candidate = max(t-span, r)
        # if no such restart, candidate = t-span
        best_r = None
        for r in sorted_restarts:
            if r < t:
                if best_r is None or r > best_r:
                    best_r = r
        if best_r is not None:
            lower_bound = max(t - span, best_r)
        else:
            lower_bound = t - span

        # collect samples in window: time in [lower_bound, t), i.e. >= lower_bound and < t
        window_indices = [j for j in range(n) if samples[j]["time"] >= lower_bound and samples[j]["time"] < t]

        num_samples = len(window_indices)
        num_missing = 0
        values_in_window = []
        for j in window_indices:
            jm = is_missing_val[j] or flagged[j]
            if jm:
                num_missing += 1
            else:
                values_in_window.append(samples[j]["value"])

        usable = (num_samples >= min_samples) and (num_missing <= max_missing) and (len(values_in_window) >= 1)

        mean_val = None
        if usable:
            vals = sorted(values_in_window)
            if len(vals) > trim_over:
                vals = vals[1:-1]  # remove one lowest and one highest
            s = sum(vals)
            cnt = len(vals)
            m = s / cnt
            mean_val = round_half_away_from_zero(m)

        rank = None
        own_missing = is_missing_val[i] or flagged[i]
        if (not is_missing_val[i]) and usable:
            # rank based on value vs window values (not excluding trimmed ones), including own value
            all_vals = values_in_window + [val]
            # rank: sort descending, equal values get last place of their tied group
            sorted_desc = sorted(all_vals, reverse=True)
            # find rank of val: count of values > val, plus number of values equal to val (including itself)
            # rank = position such that equal values share the last place
            greater_count = sum(1 for v in all_vals if v > val)
            equal_count = sum(1 for v in all_vals if v == val)
            rank = greater_count + equal_count

        this_flagged = False
        if rank is not None:
            if mean_val is not None:
                if abs(val - mean_val) >= limit:
                    this_flagged = True

        flagged[i] = this_flagged

        result[i] = {
            "time": t,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank,
            "flagged": this_flagged
        }

    # output ordered by time descending, ties in original input order
    output_order = sorted(range(n), key=lambda i: (-samples[i]["time"], i))
    return [result[i] for i in output_order]
