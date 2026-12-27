def solve(data):
    rules_in = data.get("rules", []) or []
    default_open = data.get("default", "open") == "open"
    max_gap = data.get("max_gap", 0) or 0

    # Resolve protocols (null inherits from previous listed rule, default "any")
    resolved = []
    prev_proto = "any"
    for r in rules_in:
        p = r.get("protocol")
        if p is None:
            p = prev_proto
        prev_proto = p
        resolved.append((p, r))

    PORTS = 65536  # index 0 unused; ports 1..65535

    def protos_for(p):
        if p == "any":
            return ["tcp", "udp"]
        return [p]

    result = {}
    for proto in ("tcp", "udp"):
        # per-port state
        state = [None] * PORTS  # None = undecided, else ("open"/"close", rule_no)
        limits = [None] * PORTS  # min limit of open rules read (None = none)
        finished = [False] * PORTS
        for idx, (p, r) in enumerate(resolved):
            rule_no = idx + 1
            if not r.get("enabled", True):
                continue
            if proto not in protos_for(p):
                continue
            lo = r["from"]
            hi = r["to"] if r.get("to") is not None else lo
            action = r["action"]
            limit = r.get("limit")
            final = bool(r.get("final", False))
            for port in range(lo, hi + 1):
                if finished[port]:
                    continue
                if action == "reset":
                    state[port] = None
                    limits[port] = None
                else:
                    state[port] = (action, rule_no)
                    if action == "open" and limit is not None:
                        if limits[port] is None or limit < limits[port]:
                            limits[port] = limit
                if final:
                    finished[port] = True

        # Compute open status and per-port (limit, rule) info
        is_open = [False] * PORTS
        for port in range(1, PORTS):
            if state[port] is None:
                is_open[port] = default_open
            else:
                is_open[port] = state[port][0] == "open"

        # Build raw segments: consecutive open ports with same limit
        # Attribute rule: the rule deciding the most open ports, ties -> highest number
        def rule_of(port):
            if state[port] is None:
                return 0
            return state[port][1]

        # Group open ports into runs of same limit
        runs = []  # (from, to, limit)
        port = 1
        while port < PORTS:
            if not is_open[port]:
                port += 1
                continue
            lim = limits[port]
            start = port
            while port + 1 < PORTS and is_open[port + 1] and limits[port + 1] == lim:
                port += 1
            runs.append([start, port, lim])
            port += 1

        # Merge runs with same limit separated by small gaps consisting only of
        # default-closed ports with no rule deciding them.
        def gap_ok(a_end, b_start):
            # ports a_end+1 .. b_start-1
            gap_len = b_start - a_end - 1
            if gap_len > max_gap:
                return False
            if gap_len <= 0:
                return True
            for q in range(a_end + 1, b_start):
                if is_open[q] or state[q] is not None:
                    return False
            return True

        merged = []
        for run in runs:
            if merged:
                last = merged[-1]
                if last[2] == run[2] and gap_ok(last[1], run[0]):
                    last[1] = run[1]
                    continue
            merged.append(list(run))

        out_ranges = []
        for lo, hi, lim in merged:
            counts = {}
            for q in range(lo, hi + 1):
                if is_open[q]:
                    rn = rule_of(q)
                    counts[rn] = counts.get(rn, 0) + 1
            # choose max count, ties -> highest rule number
            best = None
            for rn, c in counts.items():
                if best is None or c > counts[best] or (c == counts[best] and rn > best):
                    best = rn
            out_ranges.append({"from": lo, "to": hi, "limit": lim, "rule": best})

        total_open = sum(1 for q in range(1, PORTS) if is_open[q])
        result[proto] = {"open": total_open, "ranges": out_ranges}

    return result
