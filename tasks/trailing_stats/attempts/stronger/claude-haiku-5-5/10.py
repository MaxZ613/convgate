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
    # Process in time order so flagged samples can be treated as missing for later windows.
    order = sorted(range(n), key=lambda i: (samples[i]["time"], i))

    # Effective value for each sample as seen by later windows: None if missing or flagged.
    effective = [samples[i]["value"] for i in range(n)]
    flagged_flag = [False] * n
    results = [None] * n

    # Sorted list of (time, index) for window lookup
    by_time = sorted(range(n), key=lambda i: (samples[i]["time"], i))
    times_sorted = [samples[i]["time"] for i in by_time]

    def round_half_toward_zero(num, den):
        # num/den with den > 0; round to nearest, ties toward zero
        q, r = divmod(abs(num), den)
        # compare 2r with den
        if 2 * r > den or (2 * r == den and False):
            q += 1
        elif 2 * r == den:
            # tie: toward zero -> keep q (magnitude floor)
            pass
        res = q if num >= 0 else -q
        return res

    for i in order:
        t = samples[i]["time"]
        lo_t = t - span
        # window: times in [t - span, t) ; excluding same-time samples
        lo_idx = bisect_left(times_sorted, lo_t)
        hi_idx = bisect_left(times_sorted, t)
        # restart cut: latest restart strictly before t
        # restarts taken before t: restart time < t ; cut window to samples with time >= restart time
        ri = bisect_left(restarts, t)  # restarts < t are restarts[:ri]
        if ri > 0:
            cut = restarts[ri - 1]
            lo_idx = max(lo_idx, bisect_left(times_sorted, cut))
        window = [by_time[k] for k in range(lo_idx, hi_idx)]

        count = len(window)
        vals_present = []
        missing = 0
        for j in window:
            v = effective[j]
            if v is None:
                missing += 1
            else:
                vals_present.append(v)

        usable = (count >= min_samples and missing <= max_missing
                  and len(vals_present) >= 1)

        own = samples[i]["value"]
        mean = None
        rank = None
        flagged = False

        if usable:
            vs = sorted(vals_present)
            m = len(vs)
            if m > trim_over:
                core = vs[1:-1]
            else:
                core = vs
            s = sum(core)
            c = len(core)
            mean = round_half_toward_zero(s, c)

            if own is not None:
                # rank among window values plus own value, highest first, ties get last place
                # rank = 1 + count of values strictly greater than own, counting all
                # ties at position: last of the places they take up together
                all_vals = vals_present + [own]
                all_sorted = sorted(all_vals)
                total = len(all_sorted)
                # number of values <= own
                le = bisect_right(all_sorted, own)
                # places from highest: position p (1-based from top) of value v is total - idx
                # for group of equal values, last place = total - (number strictly less) index...
                # highest-first ordering: values > own occupy places 1..g, equals occupy g+1..g+e
                gt = total - le
                rank = gt + sum(1 for _ in [0]) * 0  # placeholder
                # places occupied by equals: gt+1 .. gt+e; last of them = gt + e = le-(lt) + gt ...
                e = le - bisect_left(all_sorted, own)
                rank = gt + e
                if abs(own - mean) >= limit:
                    flagged = True

        results[i] = {
            "time": t,
            "samples": count,
            "missing": missing,
            "mean": mean,
            "rank": rank,
            "flagged": flagged,
        }

        if flagged:
            effective[i] = None
            flagged_flag[i] = True

    out = [r for r in results]
    # latest first; stable for equal times (input order)
    idx_sorted = sorted(range(n), key=lambda i: (-samples[i]["time"], i))
    return [out[i] for i in idx_sorted]
