from bisect import bisect_left, bisect_right


def solve(data):
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    # Original index of each sample, used to keep input order for equal times.
    indexed = [(s["time"], i, s["value"]) for i, s in enumerate(samples)]
    indexed.sort(key=lambda x: (x[0], x[1]))
    times = [x[0] for x in indexed]

    # Flagged status is determined in increasing time order, since flagged
    # samples become missing for later windows. Samples at the same time do
    # not see each other (window excludes same-time samples).
    flagged = [False] * len(samples)
    results = [None] * len(samples)

    def round_half_toward_zero(num, den):
        # num/den with den > 0; round to nearest, ties toward zero.
        q, r = divmod(abs(num), den)
        # magnitude rounding
        twice = 2 * r
        if twice > den or (twice == den and False):
            q += 1
        elif twice == den:
            # tie: toward zero -> keep q (the smaller magnitude)
            pass
        return q if num >= 0 else -q

    # Process groups of equal time together; within a group, the window is the
    # same for all members, and flags of group members don't affect each other.
    n = len(indexed)
    i = 0
    while i < n:
        j = i
        t = indexed[i][0]
        while j < n and indexed[j][0] == t:
            j += 1
        group = indexed[i:j]

        lo_time = t - span
        # Samples with lo_time <= time < t
        start = bisect_left(times, lo_time)
        end = bisect_left(times, t)
        # Restart cut: latest restart strictly before t and >= ... samples taken
        # before the latest restart (time < restart) are excluded when the
        # sample is taken later than that restart (t > restart).
        r_idx = bisect_left(restarts, t)  # restarts strictly less than t
        if r_idx > 0:
            cut = restarts[r_idx - 1]
            start = max(start, bisect_left(times, cut))

        window_entries = indexed[start:end]
        # Window values: missing are None or flagged samples.
        win_vals = []
        for (tt, idx, v) in window_entries:
            if v is None or flagged[idx]:
                win_vals.append(None)
            else:
                win_vals.append(v)

        total = len(win_vals)
        missing = sum(1 for v in win_vals if v is None)
        present = [v for v in win_vals if v is not None]

        usable = (total >= min_samples and missing <= max_missing
                  and len(present) >= 1)

        if usable:
            vals = sorted(present)
            if len(vals) > trim_over:
                core = vals[1:-1]
            else:
                core = vals
            s = sum(core)
            mean = round_half_toward_zero(s, len(core))
        else:
            mean = None

        # Compute per-sample results for this group (flags decided afterwards).
        group_flags = []
        for (tt, idx, v) in group:
            if usable and v is not None:
                # rank among window values (including trimmed) plus own value
                greater_or_equal = sum(1 for x in present if x >= v) + 1
                # rank: values ordered descending; equal values take last place
                # the own value is included in the ordering; number of values
                # >= v counts own value once.
                rank = greater_or_equal
                flag = abs(v - mean) >= limit
            else:
                rank = None
                flag = False
            group_flags.append((idx, flag))
            results[idx] = {
                "time": tt,
                "samples": total,
                "missing": missing,
                "mean": mean,
                "rank": rank,
                "flagged": flag,
            }
        for idx, flag in group_flags:
            flagged[idx] = flag

        i = j

    out = [results[k] for k in range(len(samples))]
    out.sort(key=lambda r: -r["time"])
    return out
