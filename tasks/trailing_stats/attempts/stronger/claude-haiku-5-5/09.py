def solve(data):
    from bisect import bisect_left, bisect_right

    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    n = len(samples)
    # Process in time order (stable by original index) so flagging of earlier samples
    # affects later windows.
    order = sorted(range(n), key=lambda i: (samples[i]["time"], i))

    # Current effective value per sample: None means missing (original null or flagged).
    eff = [s["value"] for s in samples]

    # Times and indices sorted by time for window queries.
    times_sorted = [samples[i]["time"] for i in order]

    results = {}

    def floor_div_round(total, cnt):
        # round total/cnt to nearest integer, halves toward zero
        # compute exact rational rounding
        from fractions import Fraction
        q = Fraction(total, cnt)
        neg = q < 0
        a = -q if neg else q
        fl = a.numerator // a.denominator
        frac = a - fl
        if frac > Fraction(1, 2):
            r = fl + 1
        elif frac < Fraction(1, 2):
            r = fl
        else:
            r = fl  # tie -> toward zero (a is absolute value)
        return -r if neg else r

    for idx in order:
        t = samples[idx]["time"]
        # window: times in [t - span, t), and not before the latest restart < t
        lo_t = t - span
        # restart cut: latest restart strictly before t
        ri = bisect_left(restarts, t)  # restarts[:ri] are < t
        if ri > 0:
            lo_t = max(lo_t, restarts[ri - 1])
            # samples at exactly restart time are not before restart -> keep those with time >= restart
        # window members: samples j with lo_t <= time < t, but for restart cut we need
        # time >= restart (samples taken at restart time count as not before it)
        a = bisect_left(times_sorted, lo_t)
        b = bisect_left(times_sorted, t)
        members = [order[k] for k in range(a, b)]
        # Remove members that are taken before the restart: time < restart already excluded by lo_t
        # For a restart exactly at lo_t, times == restart are included (fine).

        cnt = len(members)
        vals = [eff[j] for j in members]
        missing = sum(1 for v in vals if v is None)
        present = [v for v in vals if v is not None]

        usable = (cnt >= min_samples and missing <= max_missing and len(present) >= 1)

        if not usable:
            mean = None
            rank = None
            flagged = False
        else:
            if len(present) > trim_over:
                srt = sorted(present)
                core = srt[1:-1]
            else:
                core = present
            total = sum(core)
            mean = floor_div_round(total, len(core))
            own = eff[idx]
            if own is None:
                rank = None
                flagged = False
            else:
                # rank among window values plus own value (own value counts among ranked set)
                # rank = 1 + count of values strictly greater than own, among window present values
                # (own value itself is in the list; equal values share last place)
                greater = sum(1 for v in present if v > own)
                ge = greater + sum(1 for v in present if v == own) + 1
                # equal values all share the last of their places: rank = number of values >= own, plus 1 for own
                # Combined list = present + [own]; rank = count of values >= own in combined list
                rank = ge
                flagged = abs(own - mean) >= limit
        results[idx] = {
            "time": t,
            "samples": cnt,
            "missing": missing,
            "mean": mean,
            "rank": rank,
            "flagged": flagged,
        }
        if flagged:
            eff[idx] = None

    out = [results[i] for i in sorted(range(n), key=lambda i: (-samples[i]["time"], i))]
    return out
