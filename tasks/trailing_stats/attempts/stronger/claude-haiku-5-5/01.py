from bisect import bisect_left, bisect_right


def solve(data):
    samples = data.get("samples", [])
    restarts = sorted(data.get("restarts", []))
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    n = len(samples)
    # Process in time order; ties keep original index order for determinism.
    order = sorted(range(n), key=lambda i: (samples[i]["time"], i))
    times_sorted = [samples[i]["time"] for i in order]

    # Flag state: samples that have been flagged become "missing" for later windows.
    flagged_flag = [False] * n

    # Results indexed by original position.
    results = [None] * n

    # Process samples in increasing time; samples at the same time do not
    # see each other (window excludes time t), so they can be handled together
    # with windows computed from strictly earlier times only.
    # Precompute per-sample results sequentially by time groups.
    i = 0
    m = len(order)
    while i < m:
        j = i
        t = times_sorted[i]
        while j < m and times_sorted[j] == t:
            j += 1
        group = order[i:j]

        # Determine the window start cut by restarts.
        # Restarts strictly before t cut the window: window starts after the
        # latest restart r with r < t (samples at r are excluded only if
        # they are before the restart; samples at exactly r are not before it,
        # so the cut keeps samples taken at time >= r... but samples taken
        # "before restart" are those with time < r).
        # A sample at time s is cut off if there is a restart r with s < r < t
        # or equivalently s < r <= t? Restart at t itself doesn't cut own window.
        # Samples taken at time r are not taken before the restart, so they
        # are cut: keep s >= r for restarts r < t... Samples at time exactly
        # r are "taken at the time of restart" and count as not before it,
        # hence they are kept with window cut defined as s >= r.
        # Restarts with r == t do not affect this group.
        last_r = None
        k = bisect_left(restarts, t)  # restarts strictly less than t
        if k > 0:
            last_r = restarts[k - 1]
        lo_time = t - span
        if last_r is not None:
            lo_bound = max(lo_time, last_r)
        else:
            lo_bound = lo_time

        # Candidates: samples with time in [lo_bound, t).
        a = bisect_left(times_sorted, lo_bound)
        b = bisect_left(times_sorted, t)
        window_idx = [order[x] for x in range(a, b)]

        for idx in group:
            cnt = 0
            miss = 0
            vals = []
            for w in window_idx:
                s = samples[w]
                if flagged_flag[w]:
                    # flagged samples count as missing
                    cnt += 1
                    miss += 1
                    continue
                cnt += 1
                if s["value"] is None:
                    miss += 1
                else:
                    vals.append(s["value"])

            usable = (cnt >= min_samples and miss <= max_missing and len(vals) >= 1)
            if not usable:
                results[idx] = {
                    "time": t,
                    "samples": cnt,
                    "missing": miss,
                    "mean": None,
                    "rank": None,
                    "flagged": False,
                }
                continue

            use = sorted(vals)
            if len(use) > trim_over:
                core = use[1:-1]
            else:
                core = use
            total = sum(core)
            q, r = divmod(total, len(core))
            # exact rounding: nearest, ties toward zero
            # compute value = total / len(core)
            d = len(core)
            num = total
            # floor-based nearest with ties toward zero
            fl = num // d
            rem = num - fl * d  # 0 <= rem < d
            if 2 * rem < d:
                mean = fl
            elif 2 * rem > d:
                mean = fl + 1
            else:
                # exact tie: choose the one closer to zero
                mean = fl if fl >= 0 else fl + 1
                # for tie with fl negative: candidates fl and fl+1; closer to zero is fl+1
                # for fl >= 0: candidates fl and fl+1; closer to zero is fl
            mean = int(mean)

            s_own = samples[idx]
            if s_own["value"] is None or flagged_flag[idx]:
                # own value missing -> no rank
                rank = None
                flagged = False
            else:
                v = s_own["value"]
                # rank among window values (including trimmed), highest first;
                # rank = count of values >= v (last of tied places) counting own value
                # place of value v among window values + own: number of values >= v
                # including own sample.
                ge = sum(1 for x in vals if x >= v) + 1
                rank = ge
                flagged = abs(v - mean) >= limit

            results[idx] = {
                "time": t,
                "samples": cnt,
                "missing": miss,
                "mean": mean,
                "rank": rank,
                "flagged": flagged,
            }

            if flagged:
                flagged_flag[idx] = True

        i = j

    # Output: latest first; ties in original order.
    out_order = sorted(range(n), key=lambda i: (-samples[i]["time"], i))
    return [results[i] for i in out_order]
