def solve(data):
    rules_in = data.get("rules", []) or []
    default_open = data.get("default", "open") == "open"
    max_gap = data.get("max_gap", 0)

    # Resolve protocols (null inherits from previous rule, default any)
    resolved = []
    prev_proto = "any"
    for idx, r in enumerate(rules_in, start=1):
        p = r.get("protocol")
        if p is None:
            p = prev_proto
        prev_proto = p
        resolved.append((idx, r, p))

    N = 65536  # ports 1..65535 used; index by port

    result = {}
    for proto in ("tcp", "udp"):
        # per-port state
        state = [None] * N        # None = undecided, True = open, False = closed
        rule_of = [0] * N         # rule number deciding (0 = default)
        limit_of = [None] * N     # min limit over open rules read
        has_limit = [False] * N
        stopped = [False] * N     # final reached

        for idx, r, p in resolved:
            if not r.get("enabled", True):
                continue
            if not (p == "any" or p == proto):
                continue
            lo = r["from"]
            hi = r.get("to")
            if hi is None:
                hi = lo
            action = r["action"]
            lim = r.get("limit")
            final = r.get("final", False)
            for port in range(lo, hi + 1):
                if stopped[port]:
                    continue
                if action == "reset":
                    state[port] = None
                    rule_of[port] = 0
                    limit_of[port] = None
                    has_limit[port] = False
                elif action == "open":
                    state[port] = True
                    rule_of[port] = idx
                    if lim is not None:
                        if not has_limit[port] or lim < limit_of[port]:
                            limit_of[port] = lim
                        has_limit[port] = True
                else:  # close
                    state[port] = False
                    rule_of[port] = idx
                if final:
                    stopped[port] = True

        # Determine open status and attributes for each port
        is_open = [False] * N
        for port in range(1, N):
            if state[port] is None:
                is_open[port] = default_open
                rule_of[port] = 0
            else:
                is_open[port] = state[port]
        # Limits only for open ports
        def plim(port):
            return limit_of[port] if has_limit[port] else None

        open_count = sum(1 for port in range(1, N) if is_open[port])

        # Build raw maximal runs of open ports with equal limit
        raw = []  # [start, end, limit]
        for port in range(1, N):
            if is_open[port]:
                l = plim(port)
                if raw and raw[-1][1] == port - 1 and raw[-1][2] == l:
                    raw[-1][1] = port
                else:
                    raw.append([port, port, l])

        # Merge with gaps: gap ports all closed by default (no rule) and <= max_gap
        def gap_ok(a_end, b_start):
            # ports a_end+1 .. b_start-1
            ports = range(a_end + 1, b_start)
            if len(ports) > max_gap:
                return False
            for q in ports:
                if is_open[q] or rule_of[q] != 0:
                    return False
            return True

        merged = []
        for seg in raw:
            if merged:
                last = merged[-1]
                if last[2] == seg[2] and gap_ok(last[1], seg[0]):
                    # Merge: the gap ports are closed; they're included in the range
                    last[1] = seg[1]
                    last[3].append(seg)
                    continue
            merged.append([seg[0], seg[1], seg[2], [seg]])

        ranges = []
        for start, end, lim, parts in merged:
            # Count decisions among open ports in [start, end]
            counts = {}
            for port in range(start, end + 1):
                if is_open[port]:
                    rn = rule_of[port]
                    counts[rn] = counts.get(rn, 0) + 1
            best_rule = 0
            best_cnt = -1
            for rn, c in counts.items():
                if c > best_cnt or (c == best_cnt and rn > best_rule):
                    best_cnt = c
                    best_rule = rn
            ranges.append({"from": start, "to": end, "limit": lim, "rule": best_rule})

        result[proto] = {"open": open_count, "ranges": ranges}

    return result
