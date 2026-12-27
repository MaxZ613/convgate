def solve(data):
    rules_in = data.get("rules", []) or []
    default_open = (data.get("default") == "open")
    max_gap = int(data.get("max_gap", 0))

    # Resolve protocols (null inherits from previous rule, starting with "any")
    resolved = []
    prev_proto = "any"
    for r in rules_in:
        p = r.get("protocol")
        if p is None:
            p = prev_proto
        prev_proto = p
        resolved.append((r, p))

    def protos_for(p):
        if p == "any":
            return ["tcp", "udp"]
        return [p]

    result = {}
    for proto in ("tcp", "udp"):
        N = 65536
        # per-port state
        state = [None] * N  # None = undecided; "open"/"close"/"reset" handled via state
        decided_by = [0] * N  # rule number deciding (0 = default)
        is_open = [default_open] * N
        limit_min = [None] * N  # min limit among open rules read
        final_stop = [False] * N
        # Track which rules touch each port's decision for the "most decides" rule
        for idx, (r, rp) in enumerate(resolved, start=1):
            if not r.get("enabled", True):
                continue
            if proto not in protos_for(rp):
                continue
            lo = r["from"]
            hi = r["to"] if r.get("to") is not None else lo
            action = r["action"]
            limit = r.get("limit")
            final = bool(r.get("final", False))
            for port in range(lo, hi + 1):
                if final_stop[port]:
                    continue
                if action == "reset":
                    is_open[port] = default_open
                    decided_by[port] = 0
                    limit_min[port] = None
                else:
                    is_open[port] = (action == "open")
                    decided_by[port] = idx
                    if action == "open" and limit is not None:
                        if limit_min[port] is None or limit < limit_min[port]:
                            limit_min[port] = limit
                if final:
                    final_stop[port] = True

        # Effective limit for open ports
        def lim(port):
            return limit_min[port] if is_open[port] else None

        # Build raw ranges of open ports with same limit (None is its own limit)
        # First, group into maximal runs of consecutive open ports with equal limit
        runs = []  # [start, end, limit]
        port = 1
        while port < N:
            if is_open[port]:
                L = lim(port)
                start = port
                while port + 1 < N and is_open[port + 1] and lim(port + 1) == L:
                    port += 1
                runs.append([start, port, L])
            port += 1

        # Merge runs across short gaps: gap ports all closed by default, none decided by rule,
        # same limit on both sides, gap length <= max_gap
        merged = []
        for run in runs:
            if merged:
                prev = merged[-1]
                gap_start = prev[1] + 1
                gap_end = run[0] - 1
                gap_len = gap_end - gap_start + 1
                if (prev[2] == run[2] and gap_len <= max_gap and gap_len >= 0
                        and all((not is_open[p]) and decided_by[p] == 0 for p in range(gap_start, gap_end + 1))
                        and not default_open):
                    prev[1] = run[1]
                    continue
            merged.append(list(run))

        ranges = []
        for start, end, L in merged:
            # Count deciders over open ports in [start, end]
            counts = {}
            for p in range(start, end + 1):
                if is_open[p]:
                    d = decided_by[p]
                    counts[d] = counts.get(d, 0) + 1
            best = None
            best_cnt = -1
            for d, c in counts.items():
                if c > best_cnt or (c == best_cnt and d > best):
                    best_cnt = c
                    best = d
            ranges.append({"from": start, "to": end, "limit": L, "rule": best})

        open_count = sum(1 for p in range(1, N) if is_open[p])
        result[proto] = {"open": open_count, "ranges": ranges}

    return result
