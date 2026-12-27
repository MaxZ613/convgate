def solve(data):
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    n = len(samples)
    # original index to preserve stable order for same time
    indexed = list(enumerate(samples))

    # Sort by time, then by original index (stable)
    order = sorted(range(n), key=lambda i: (samples[i]["time"], i))

    # effective_missing[i] = True if sample i is missing (original null or flagged)
    effective_missing = [s["value"] is None for s in samples]
    effective_value = [s["value"] for s in samples]

    results = [None] * n

    # process in time order
    for idx in order:
        s = samples[idx]
        t = s["time"]

        # find the most recent restart strictly before t
        cutoff = None
        for r in restarts:
            if r < t:
                if cutoff is None or r > cutoff:
                    cutoff = r

        window_start = t - span
        if cutoff is not None and cutoff > window_start:
            window_start = cutoff

        # window holds samples taken from window_start up to t, excluding t
        # i.e. window_start <= time < t
        window_indices = []
        for j in order:
            if j == idx:
                continue
            tj = samples[j]["time"]
            if window_start <= tj < t:
                window_indices.append(j)

        num_samples = len(window_indices)
        num_missing = sum(1 for j in window_indices if effective_missing[j])

        usable = (num_samples >= min_samples) and (num_missing <= max_missing) and (num_missing < num_samples)

        mean_val = None
        rank_val = None
        flagged = False

        if usable:
            values = [effective_value[j] for j in window_indices if not effective_missing[j]]
            vals_for_mean = values[:]
            if len(vals_for_mean) > trim_over:
                vals_for_mean = sorted(vals_for_mean)
                vals_for_mean = vals_for_mean[1:-1]

            total = sum(vals_for_mean)
            cnt = len(vals_for_mean)
            # round to nearest, half away... no, half towards zero
            if cnt > 0:
                from fractions import Fraction
                frac = Fraction(total, cnt)
                # round half to even? no - round half towards zero
                floor_val = frac.numerator // frac.denominator
                # Python's // is floor division, need careful handling
                import math
                q, r = divmod(total, cnt)
                # divmod with cnt>0 gives floor division result
                # we want rounding of total/cnt
                # compute using fractions properly
                num = total
                den = cnt
                if den < 0:
                    num = -num
                    den = -den
                # now den > 0
                twice = 2 * num
                base = twice // den  # floor(2*num/den)
                rem = twice - base * den
                if rem == 0:
                    # exactly at .0 after dividing by 2 means it's an integer or half
                    pass
                # Let's do simpler: use Fraction and round half to zero manually
                f = Fraction(num, den)
                floor_f = f.numerator // f.denominator  # floor
                diff = f - floor_f
                if diff < Fraction(1,2):
                    mean_val = floor_f
                elif diff > Fraction(1,2):
                    mean_val = floor_f + 1
                else:
                    # exactly half, round towards zero
                    candidates = [floor_f, floor_f + 1]
                    mean_val = min(candidates, key=lambda x: (abs(x), x))
            else:
                mean_val = None

            # rank: only if sample's own value is not missing
            if not effective_missing[idx]:
                own_val = effective_value[idx]
                all_vals = [effective_value[j] for j in window_indices if not effective_missing[j]] + [own_val]
                # also need to include values that are not missing from window (not trimmed, trimming only for mean)
                sorted_vals = sorted(all_vals, reverse=True)
                # rank = position of own_val, with ties getting last place among equal
                # find count of values >= own_val (since ties share last place in that group)
                count_ge = sum(1 for v in sorted_vals if v >= own_val)
                rank_val = count_ge

            if rank_val is not None and mean_val is not None:
                if abs(own_val - mean_val) >= limit:
                    flagged = True

        if flagged:
            effective_missing[idx] = True

        results[idx] = {
            "time": t,
            "samples": num_samples,
            "missing": num_missing,
            "mean": mean_val,
            "rank": rank_val,
            "flagged": flagged
        }

    # output ordered by time, latest first; same time in order of appearance in samples
    output_order = sorted(range(n), key=lambda i: (-samples[i]["time"], i))
    return [results[i] for i in output_order]
