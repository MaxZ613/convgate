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
    # Process samples in time order (stable by original index) so that
    # flagged status of earlier samples is known before later windows.
    order = sorted(range(n), key=lambda i: (samples[i]["time"], i))

    # Map each sample to the flagged-status-aware value used in windows.
    # effective[i] = value or None (missing, including flagged samples).
    effective = [s["value"] for s in samples]

    # Times and indices of samples sorted by time for window lookup.
    # We need, for a window [lo, hi) in time terms, the samples in it
    # with their effective values. Since flags are determined progressively,
    # we maintain a list of processed samples sorted by time.
    import bisect as _b

    proc_times = []   # sorted times of processed samples
    proc_idx = []     # corresponding original indices (parallel to proc_times)

    results = [None] * n

    def round_half_toward_zero(num, den):
        # num/den with den > 0; round to nearest, ties toward zero
        q, r = divmod(abs(num), den)
        # compare 2r with den
        if 2 * r > den or (2 * r == den):
            if 2 * r == den:
                q = q  # tie -> toward zero: keep floor of absolute value
            else:
                q += 1
        if num < 0:
            q = -q
        return q

    # Group by time: all samples with the same time share the same window
    # content (window excludes samples at time t), but flags of same-time
    # samples don't affect each other's windows. So compute windows for a
    # time group before inserting any of that group.
    i = 0
    while i < len(order):
        j = i
        t = samples[order[i]]["time"]
        while j < len(order) and samples[order[j]]["time"] == t:
            j += 1
        group = order[i:j]

        # Window start: t - span, inclusive. Restart cut: last restart strictly
        # before t (samples at restart time are not cut by it and don't count
        # as before it; a window of a sample at t > R excludes samples < R).
        lo_t = t - span
        # restarts strictly less than t
        k = bisect_left(restarts, t)
        if k > 0:
            R = restarts[k - 1]
            if R > lo_t:
                lo_t = R
        # Window contains samples with time in [lo_t, t) .
        # But restart rule: samples taken before restart excluded, i.e. time >= R.
        # Samples at time exactly R are "taken at restart", not before it, so kept.
        a = bisect_left(proc_times, lo_t)
        b = bisect_left(proc_times, t)
        win_vals = [effective[proc_idx[p]] for p in range(a, b)]
        total = b - a
        missing = sum(1 for v in win_vals if v is None)
        present = [v for v in win_vals if v is not None]

        usable = (total >= min_samples and missing <= max_missing
                  and len(present) >= 1)

        mean = None
        if usable:
            vals = sorted(present)
            if len(vals) > trim_over:
                vals = vals[1:-1]
            s = sum(vals)
            m = len(vals)
            mean = round_half_toward_zero(s, m)

        # Compute per-sample results for this group.
        flags_now = []
        for gi in group:
            v = samples[gi]["value"]
            rank = None
            flagged = False
            if usable and v is not None:
                # rank among window values (present) plus own value
                greater_or_equal = sum(1 for x in present if x >= v) + 1
                rank = greater_or_equal
                if abs(v - mean) >= limit:
                    flagged = True
            results[gi] = {
                "time": t,
                "samples": total,
                "missing": missing,
                "mean": mean,
                "rank": rank,
                "flagged": flagged,
            }
            flags_now.append((gi, flagged))

        # Insert group into processed list; flagged samples become missing.
        for gi, flagged in flags_now:
            if flagged:
                effective[gi] = None
            pos = bisect_right(proc_times, t)
            proc_times.insert(pos, t)
            proc_idx.insert(pos, gi)

        i = j

    out = [results[i] for i in order]
    out.reverse()
    # Latest first; ties in original order. Reverse of ascending (time, index)
    # gives descending time but reversed index order within a time; fix that.
    out.sort(key=lambda r: -r["time"])
    # Within same time, restore original input order.
    time_groups = {}
    for idx in range(n):
        time_groups.setdefault(samples[idx]["time"], []).append(idx)
    final = []
    for t in sorted(time_groups.keys(), reverse=True):
        for idx in time_groups[t]:
            final.append(results[idx])
    return final
