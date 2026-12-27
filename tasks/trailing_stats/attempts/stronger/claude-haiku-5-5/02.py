def solve(data):
    samples = data.get("samples", [])
    restarts = sorted(data.get("restarts", []))
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    # Process samples in time order, but keep original index for stable output ordering.
    indexed = list(enumerate(samples))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))

    flagged_flags = {}  # original index -> bool
    results_by_index = {}

    def round_half_toward_zero(num, den):
        # num/den with den > 0; round to nearest, ties toward zero
        q, r = divmod(abs(num), den)
        # compare 2r with den
        if 2 * r > den or (2 * r == den and False):
            q += 1
        elif 2 * r == den:
            # tie: toward zero -> keep q (magnitude floor)
            pass
        return q if num >= 0 else -q

    # Keep a list of processed samples (for windows): (time, value_or_None, is_flagged_missing)
    processed = []  # list of (time, effective_value) where effective_value None means missing

    # Samples are processed in time order; windows only reference strictly earlier times,
    # so samples at the same time don't see each other.
    i = 0
    n = len(indexed)
    while i < n:
        t = indexed[i][1]["time"]
        group = []
        while i < n and indexed[i][1]["time"] == t:
            group.append(indexed[i])
            i += 1

        # Determine the restart cutoff: latest restart strictly before t.
        cutoff = None
        for r in restarts:
            if r < t:
                cutoff = r
            else:
                break

        lo = t - span
        window = []
        for (pt, pv) in processed:
            if pt < lo or pt >= t:
                continue
            if cutoff is not None and pt < cutoff:
                continue
            window.append(pv)

        # Compute stats for this group's window (same for all samples at time t).
        total = len(window)
        missing = sum(1 for v in window if v is None)
        usable = (total >= min_samples and missing <= max_missing
                  and missing < total)

        mean = None
        if usable:
            vals = sorted(v for v in window if v is not None)
            if len(vals) > trim_over:
                core = vals[1:-1]
            else:
                core = vals
            s = sum(core)
            cnt = len(core)
            mean = round_half_toward_zero(s, cnt)

        group_entries = []
        for (idx, smp) in group:
            v = smp["value"]
            rank = None
            flagged = False
            if usable and v is not None:
                # rank: count of values in window (including own) >= v
                greater_or_equal = sum(1 for x in window if x is not None and x >= v)
                rank = greater_or_equal + 1 - 1 + 1  # own value included in window set below
                # Place among window values plus own value: ties take last place.
                # Number of values strictly greater than v in window = gt; ties share the last place.
                gt = sum(1 for x in window if x is not None and x > v)
                eq = sum(1 for x in window if x is not None and x == v)
                # Positions for the group of equal values (window + own): last of them
                rank = gt + eq + 1
                if abs(v - mean) >= limit:
                    flagged = True
            results_by_index[idx] = {
                "time": t,
                "samples": total,
                "missing": missing,
                "mean": mean,
                "rank": rank,
                "flagged": flagged,
            }
            group_entries.append((idx, v, flagged))

        for (idx, v, flagged) in group_entries:
            processed.append((t, None if flagged else v))

    out = [results_by_index[idx] for idx in range(len(samples))]
    out.sort(key=lambda r: r["time"], reverse=True)
    # Stable for equal times: original order preserved since sort is stable and
    # results were placed by original index.
    return out
