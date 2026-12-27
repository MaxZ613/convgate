def solve(data):
    samples = data["samples"]
    restarts = sorted(data["restarts"])
    span = data["span"]
    min_samples = data["min_samples"]
    max_missing = data["max_missing"]
    trim_over = data["trim_over"]
    limit = data["limit"]

    # Mutable per-sample state: value may become None if flagged later.
    n = len(samples)
    times = [s["time"] for s in samples]
    vals = [s["value"] for s in samples]

    # Process in time order; samples with equal time don't see each other.
    order = sorted(range(n), key=lambda i: (times[i], i))

    def round_half_to_zero(num, den):
        # num/den with den > 0; round to nearest, ties toward zero.
        if num >= 0:
            q, r = divmod(num, den)
            if 2 * r > den or (2 * r == den and False):
                q += 1
            # ties: toward zero -> for num>=0 keep q (lower)
            return q
        else:
            a = -num
            q, r = divmod(a, den)
            if 2 * r > den:
                q += 1
            return -q

    def window_restart(t):
        # latest restart strictly before t
        best = None
        for r in restarts:
            if r < t:
                best = r
            else:
                break
        return best

    results = {}
    for i in range(n):
        t = times[i]
        lo = t - span
        rs = window_restart(t)
        start_bound = lo
        if rs is not None and rs > start_bound:
            start_bound = rs
        # window: samples with start_bound <= time < t (restart: time > rs is "after")
        # Restart rule: samples taken at or after restart time count only if time >= rs.
        # Samples at time == rs are not taken before rs -> excluded when rs is the cut.
        # Window includes samples with time >= lo and time < t, and if restart exists
        # those must be taken strictly after the restart time.
        if rs is not None:
            lower_incl = max(lo, rs + 1)
        else:
            lower_incl = lo
        idxs = [j for j in range(n)
                if j != i and lower_incl <= times[j] < t]
        # Note: lo inclusive; restart at rs excludes times <= rs.
        # Restart rule for own window: lower bound is lo, restart cut uses rs+1 only
        # when sample is after restart (t > rs), which is the case here by definition.
        count = len(idxs)
        missing = sum(1 for j in idxs if vals[j] is None)
        results[i] = (count, missing, idxs)

    # Flagging depends on earlier samples' flagged status; process in time order.
    # Flagged samples become missing for later windows.
    flagged = [False] * n
    means = [None] * n
    ranks = [None] * n
    counts = [0] * n
    missings = [0] * n

    for i in order:
        t = times[i]
        lo = t - span
        rs = window_restart(t)
        lower_incl = lo if rs is None else max(lo, rs + 1)
        idxs = [j for j in range(n)
                if j != i and lower_incl <= times[j] < t]
        count = len(idxs)
        eff = {}
        for j in idxs:
            eff[j] = None if flagged[j] else vals[j]
        missing = sum(1 for j in idxs if eff[j] is None)
        counts[i] = count
        missings[i] = missing
        usable = (count >= min_samples and missing <= max_missing
                  and missing < count)
        if not usable:
            continue
        present = [eff[j] for j in idxs if eff[j] is not None]
        vs = sorted(present, reverse=True)
        if len(present) > trim_over:
            core = sorted(present)[1:-1]
        else:
            core = present
        m = round_half_to_zero(sum(core), len(core))
        means[i] = m
        if vals[i] is not None:
            # rank among window values plus own value (own value included)
            allv = present + [vals[i]]
            rank = sum(1 for x in allv if x >= vals[i])
            ranks[i] = rank
            if abs(vals[i] - m) >= limit:
                flagged[i] = True

    out = []
    for i in sorted(range(n), key=lambda k: (-times[k], k)):
        out.append({
            "time": times[i],
            "samples": counts[i],
            "missing": missings[i],
            "mean": means[i],
            "rank": ranks[i],
            "flagged": flagged[i],
        })
    return out
