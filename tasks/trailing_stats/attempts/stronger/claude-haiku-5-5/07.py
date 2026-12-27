from bisect import bisect_left, bisect_right


def solve(data):
    samples = data["samples"]
    restarts = sorted(data.get("restarts", []))
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    # Sort samples by time, keeping original order for ties (stable).
    indexed = list(enumerate(samples))
    indexed.sort(key=lambda p: (p[1]["time"], p[0]))
    order = [p[0] for p in indexed]  # original indices sorted by time

    n = len(samples)
    times = [samples[i]["time"] for i in order]
    values = [samples[i]["value"] for i in order]  # None means missing
    # Effective "missing" state changes as flagged samples become missing.
    flagged_state = [False] * n  # index in sorted order

    def round_half_to_zero(num, den):
        # num/den rounded to nearest integer, ties toward zero. den > 0.
        q, r = divmod(abs(num), den)
        # compare 2r with den
        if 2 * r > den or (2 * r == den and False):
            q += 1
        elif 2 * r == den:
            # tie: round toward zero -> keep q (magnitude floor)
            pass
        res = q if num >= 0 else -q
        return res

    results_sorted = [None] * n

    for pos in range(n):
        t = times[pos]
        # Window start index: first sample with time >= t - span, and restart cut.
        lo_time = t - span
        start = bisect_left(times, lo_time)
        end = bisect_left(times, t)  # exclude samples with time == t
        # Restart cut: latest restart strictly before t and >= lo_time boundary
        # Samples taken before that restart are excluded, i.e. time < r is excluded
        # when r <= t... restarts at time r: samples with time < r are not in window
        # if the sample's time t > r. Samples at time == r count as "not before".
        r_idx = bisect_left(restarts, t)  # restarts strictly less than t
        if r_idx > 0:
            r = restarts[r_idx - 1]
            cut = bisect_left(times, r)
            if cut > start:
                start = cut
        # Window = positions [start, end)
        win_positions = range(start, end)
        total = end - start
        missing_count = 0
        present_vals = []
        for q in win_positions:
            if values[q] is None or flagged_state[q]:
                missing_count += 1
            else:
                present_vals.append(values[q])
        usable = (
            total >= min_samples
            and missing_count <= max_missing
            and len(present_vals) >= 1
        )
        mean = None
        rank = None
        flagged = False
        if usable:
            vals = sorted(present_vals)
            if len(vals) > trim_over:
                core = vals[1:-1]
            else:
                core = vals
            s = sum(core)
            mean = round_half_to_zero(s, len(core))
            own = values[pos]
            if own is not None:
                # rank among window values (present ones) plus own, highest = 1
                allv = present_vals + [own]
                # number of values >= own  -> rank with ties taking last place
                # rank = count of values strictly greater + count equal
                ge = sum(1 for v in allv if v >= own)
                rank = ge
                if abs(own - mean) >= limit:
                    flagged = True
        results_sorted[pos] = {
            "time": t,
            "samples": total,
            "missing": missing_count,
            "mean": mean,
            "rank": rank,
            "flagged": flagged,
        }
        if flagged:
            flagged_state[pos] = True

    # Output: latest first; ties in original order. Reverse by time, keep
    # original order among same time.
    out_pairs = []
    for pos in range(n):
        out_pairs.append((times[pos], -(order[pos]), results_sorted[pos]))
    out_pairs.sort(key=lambda x: (-x[0], x[1] * -1 if False else x[1]))
    # Rebuild: latest time first, same time in original order.
    grouped = {}
    for pos in range(n):
        grouped.setdefault(times[pos], []).append((order[pos], results_sorted[pos]))
    result = []
    for t in sorted(grouped.keys(), reverse=True):
        for _, rec in sorted(grouped[t], key=lambda x: x[0]):
            result.append(rec)
    return result
