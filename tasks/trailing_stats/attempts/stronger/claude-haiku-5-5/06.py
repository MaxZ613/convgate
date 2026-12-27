from bisect import bisect_left, bisect_right


def solve(data):
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    n = len(samples)
    # Process in time order so that flags from earlier samples affect later windows.
    # Within the same time, windows never include samples with the same time,
    # so ordering among equal times does not matter for windows.
    order = sorted(range(n), key=lambda i: (samples[i]["time"], i))

    times = [s["time"] for s in samples]
    # Effective value: None if missing or flagged (flagged becomes missing for later windows).
    eff = [s["value"] for s in samples]
    flagged = [False] * n
    results = [None] * n

    # Keep the sorted list of indices by time for window queries.
    sorted_idx = sorted(range(n), key=lambda i: (times[i], i))
    sorted_times = [times[i] for i in sorted_idx]

    def window_start_bound(t):
        # Earliest time allowed in window for a sample at time t.
        lo = t - span
        # Restart cut: latest restart strictly less than t.
        k = bisect_left(restarts, t)  # restarts < t are restarts[:k]
        if k > 0:
            lo = max(lo, restarts[k - 1])
            # Samples taken at the restart time are not before it, so they are
            # excluded from earlier windows; samples at restart time count for
            # windows of later samples. Window includes samples with time >= restart.
        return lo

    for i in order:
        t = times[i]
        lo = window_start_bound(t)
        # Window: samples with time in [lo, t), but for restart case the lower
        # bound is inclusive of restart time (samples at restart are after it).
        a = bisect_left(sorted_times, lo)
        b = bisect_left(sorted_times, t)
        widx = sorted_idx[a:b]

        cnt = len(widx)
        miss = 0
        vals = []
        for j in widx:
            v = eff[j]
            if v is None:
                miss += 1
            else:
                vals.append(v)

        usable = (cnt >= min_samples and miss <= max_missing and len(vals) >= 1)

        mean = None
        rank = None
        is_flag = False

        if usable:
            tv = sorted(vals)
            m = len(tv)
            if m > trim_over:
                core = tv[1:-1]
            else:
                core = tv
            s = sum(core)
            c = len(core)
            # Round to nearest, ties toward zero.
            q, r = divmod(abs(s), c)
            # round half toward zero on absolute value
            if 2 * r > c:
                q += 1
            elif 2 * r == c:
                pass  # tie toward zero: keep q
            mean = q if s >= 0 else -q

            v = samples[i]["value"]
            if v is not None:
                # rank: number of window values >= v (including own, as highest-first
                # ordering with equal values taking the last place).
                # Place = count of values (window + own) that are >= v.
                ge = m - bisect_left(tv, v)
                rank = ge + 1
                if abs(v - mean) >= limit:
                    is_flag = True
                    flagged[i] = True

        results[i] = {
            "time": t,
            "samples": cnt,
            "missing": miss,
            "mean": mean,
            "rank": rank,
            "flagged": is_flag,
        }

        if is_flag:
            eff[i] = None

    # Output: latest first; ties in input order.
    out_idx = sorted(range(n), key=lambda i: (-times[i], i))
    return [results[i] for i in out_idx]
