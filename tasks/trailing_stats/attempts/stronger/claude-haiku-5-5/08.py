from collections import Counter


def _round_half_toward_zero(num, den):
    # num/den with den > 0; round to nearest, ties toward zero
    q, r = divmod(num, den)  # floor division
    # value = q + r/den, 0 <= r < den
    twice = 2 * r
    if twice < den:
        res = q
    elif twice > den:
        res = q + 1
    else:
        # exact tie: choose the one closer to zero
        # candidates q and q+1
        if q >= 0:
            res = q
        else:
            res = q + 1
    return res


def solve(data):
    samples = data.get("samples", [])
    restarts = sorted(data.get("restarts", []))
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    # Process in chronological order; flagged status of earlier samples affects later windows.
    # Order of processing: by time, then input order (ties: samples at same time don't see each other).
    indexed = list(enumerate(samples))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))

    # Store per-sample flagged status for lookup; a sample's "effective value" in later windows is
    # None if flagged. Samples are stored as (time, idx, effective_value_or_None).
    results = {}
    processed = []  # list of (time, idx, effective_value) in chronological order

    import bisect
    times_list = []  # parallel sorted times for processed

    for idx, s in indexed:
        t = s["time"]
        lo_t = t - span
        # window: times in [lo_t, t) i.e. excluding t
        # restarts cut: a restart r with r <= t... window excludes samples taken before latest restart r < t
        # Samples taken at time == restart are not "before" it, so cutoff is latest restart strictly < t.
        start = lo_t
        cut = None
        for r in restarts:
            if r < t:
                cut = r
            else:
                break
        if cut is not None and cut > start:
            start = cut

        # collect samples with time in [start, t)
        # processed contains only samples with time < t or same time already processed (exclude same time)
        left = bisect.bisect_left(times_list, start)
        right = bisect.bisect_left(times_list, t)
        window = processed[left:right]

        count = len(window)
        missing_vals = [v for (_, _, v) in window if v is None]
        nmissing = len(missing_vals)
        vals = [v for (_, _, v) in window if v is not None]

        usable = (count >= min_samples and nmissing <= max_missing and len(vals) >= 1)

        own = s["value"]

        if not usable:
            mean = None
            rank = None
            flagged = False
            eff = None if own is None else own
            # not usable: no rank, not flagged; effective value stays own value
            eff = own
        else:
            sv = sorted(vals)
            if len(sv) > trim_over:
                trimmed = sv[1:-1]
            else:
                trimmed = sv
            total = sum(trimmed)
            m = len(trimmed)
            mean = _round_half_toward_zero(total, m)

            if own is None:
                rank = None
                flagged = False
                eff = None
            else:
                # rank among window values plus own value, highest first, ties get last place
                allv = vals + [own]
                # number of values >= own  (highest-first ranking; ties take last place => count of >=)
                rank = sum(1 for x in allv if x >= own)
                if abs(own - mean) >= limit:
                    flagged = True
                    eff = None
                else:
                    flagged = False
                    eff = own

        results[idx] = {
            "time": t,
            "samples": count,
            "missing": nmissing,
            "mean": mean,
            "rank": rank,
            "flagged": flagged,
        }

        # insert into processed at correct position (by time, keep stable order)
        pos = bisect.bisect_right(times_list, t)
        times_list.insert(pos, t)
        processed.insert(pos, (t, idx, eff))

    out = [results[i] for i in range(len(samples))]
    # order by time, latest first; same time keeps input order
    out.sort(key=lambda r: -r["time"])
    # stable sort preserves input order among equal times
    return out
