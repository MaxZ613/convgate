def solve(data):
    rules_in = data.get("rules", []) or []
    default = data.get("default", "open")
    max_gap = int(data.get("max_gap", 0))
    MAXP = 65535

    # Resolve protocols (null inherits from previous rule in list, regardless of enabled)
    resolved = []
    prev = None
    for r in rules_in:
        p = r.get("protocol")
        if p is None:
            p = prev if prev is not None else "any"
        resolved.append(p)
        prev = p

    result = {}
    for proto in ("tcp", "udp"):
        # Per-port state arrays (index 1..MAXP)
        state = [None] * (MAXP + 2)   # 'open' / 'close' / None (undecided)
        limit = [None] * (MAXP + 2)   # min limit among open rules read
        decider = [0] * (MAXP + 2)    # rule number deciding (0 = default)
        done = [False] * (MAXP + 2)   # stopped by final

        for idx, r in enumerate(rules_in):
            if not r.get("enabled", True):
                continue
            p = resolved[idx]
            if not (p == "any" or p == proto):
                continue
            lo = int(r["from"])
            hi = r.get("to")
            hi = lo if hi is None else int(hi)
            action = r["action"]
            lim = r.get("limit")
            final = bool(r.get("final", False))
            num = idx + 1
            for port in range(lo, hi + 1):
                if done[port]:
                    continue
                if action == "reset":
                    state[port] = None
                    limit[port] = None
                    decider[port] = 0
                else:
                    state[port] = action
                    decider[port] = num
                    if action == "open" and lim is not None:
                        if limit[port] is None or lim < limit[port]:
                            limit[port] = lim
                if final:
                    done[port] = True

        # Determine open status and effective limit for each port
        is_open = [False] * (MAXP + 2)
        for port in range(1, MAXP + 1):
            if state[port] is None:
                is_open[port] = (default == "open")
                decider[port] = 0
            else:
                is_open[port] = (state[port] == "open")

        # Build raw runs of open ports with same limit (None treated as distinct key)
        # Each element: (start, end, limit, decider-counts dict)
        runs = []
        port = 1
        while port <= MAXP:
            if not is_open[port]:
                port += 1
                continue
            lim = limit[port]
            start = port
            while port + 1 <= MAXP and is_open[port + 1] and limit[port + 1] == lim:
                port += 1
            runs.append([start, port, lim])
            port += 1

        # Merge across gaps: gap ports must be closed by default (no rule decides),
        # gap length <= max_gap, and neighbouring runs share the same limit.
        merged = []
        for run in runs:
            if merged:
                last = merged[-1]
                gap_start = last[1] + 1
                gap_end = run[0] - 1
                gap_len = gap_end - gap_start + 1
                if (last[2] == run[2] and gap_len >= 0 and gap_len <= max_gap
                        and (gap_len == 0 or all(
                            (not is_open[q]) and state[q] is None
                            for q in range(gap_start, gap_end + 1)))):
                    last[1] = run[1]
                    continue
            merged.append([run[0], run[1], run[2]])

        # Compute open count and ranges with rule attribution
        open_count = sum(1 for q in range(1, MAXP + 1) if is_open[q])
        ranges = []
        for s, e, lim in merged:
            counts = {}
            for q in range(s, e + 1):
                if is_open[q]:
                    d = decider[q]
                    counts[d] = counts.get(d, 0) + 1
            best_rule = None
            best_cnt = -1
            for d, c in counts.items():
                if c > best_cnt or (c == best_cnt and d > best_rule):
                    best_cnt = c
                    best_rule = d
            ranges.append({"from": s, "to": e, "limit": lim, "rule": best_rule})

        result[proto] = {"open": open_count, "ranges": ranges}

    return result
