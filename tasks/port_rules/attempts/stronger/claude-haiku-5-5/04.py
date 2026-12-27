def solve(data):
    rules_in = data.get("rules", []) or []
    default = data.get("default", "open")
    max_gap = int(data.get("max_gap", 0))
    MAXP = 65535

    # Resolve protocols (null inherits from previous rule in list, regardless of enabled).
    resolved = []
    prev_proto = None  # None here means "any" for the first rule
    for idx, r in enumerate(rules_in):
        p = r.get("protocol")
        if p is None:
            p = prev_proto if prev_proto is not None else "any"
        prev_proto = p
        resolved.append((idx + 1, p, r))

    def protos_for(p):
        if p == "any":
            return ["tcp", "udp"]
        return [p]

    out = {}
    for proto in ("tcp", "udp"):
        # Per-port state arrays (1-indexed). Use lists for speed.
        decision = [None] * (MAXP + 2)   # None = undecided, or ("open"/"close", rule_no)
        minlimit = [None] * (MAXP + 2)   # lowest limit among open rules read
        finalized = [False] * (MAXP + 2)

        for num, p, r in resolved:
            if not r.get("enabled", True):
                continue
            if proto not in protos_for(p):
                continue
            lo = int(r["from"])
            hi = r.get("to")
            hi = lo if hi is None else int(hi)
            action = r["action"]
            limit = r.get("limit")
            final = bool(r.get("final", False))
            for port in range(lo, hi + 1):
                if finalized[port]:
                    continue
                if action == "reset":
                    decision[port] = None
                    minlimit[port] = None
                elif action == "open":
                    decision[port] = ("open", num)
                    if limit is not None:
                        if minlimit[port] is None or limit < minlimit[port]:
                            minlimit[port] = limit
                else:  # close
                    decision[port] = ("close", num)
                if final:
                    finalized[port] = True

        # Build per-port open status, limit, and rule number.
        is_open = [False] * (MAXP + 2)
        plimit = [None] * (MAXP + 2)
        prule = [0] * (MAXP + 2)
        for port in range(1, MAXP + 1):
            d = decision[port]
            if d is None:
                op = (default == "open")
                rule = 0
            else:
                op = (d[0] == "open")
                rule = d[1]
            if op:
                is_open[port] = True
                plimit[port] = minlimit[port]
                prule[port] = rule

        # Collect maximal runs of same-limit open ports (contiguous ports).
        # Each open port item: (port, limit, rule).
        # First form base segments: contiguous open ports with same limit.
        segs = []  # [from, to, limit, counts_by_rule(dict)]
        for port in range(1, MAXP + 1):
            if not is_open[port]:
                continue
            lim = plimit[port]
            if segs and segs[-1][1] == port - 1 and segs[-1][2] == lim:
                segs[-1][1] = port
                segs[-1][3][prule[port]] = segs[-1][3].get(prule[port], 0) + 1
            else:
                segs.append([port, port, lim, {prule[port]: 1}])

        # Merge with gaps: same limit, gap consists only of default-decided closed ports
        # (not decided by any rule, and closed by default), gap length <= max_gap.
        def gap_ok(a, b):
            # ports a..b inclusive all undecided and default closed
            if default == "open":
                return False
            for q in range(a, b + 1):
                if decision[q] is not None or is_open[q]:
                    return False
            return True

        merged = []
        for s in segs:
            if merged:
                m = merged[-1]
                gap_lo = m[1] + 1
                gap_hi = s[0] - 1
                if (m[2] == s[2] and gap_hi >= gap_lo
                        and gap_hi - gap_lo + 1 <= max_gap
                        and gap_ok(gap_lo, gap_hi)):
                    # merge; gap ports are default-decided (rule 0)
                    m[1] = s[1]
                    for k, v in s[3].items():
                        m[3][k] = m[3].get(k, 0) + v
                    m[3][0] = m[3].get(0, 0) + (gap_hi - gap_lo + 1)
                    continue
                if m[2] == s[2] and gap_hi < gap_lo:
                    # adjacent (should have been merged already, but safe)
                    m[1] = s[1]
                    for k, v in s[3].items():
                        m[3][k] = m[3].get(k, 0) + v
                    continue
            merged.append([s[0], s[1], s[2], dict(s[3])])

        ranges = []
        total_open = 0
        for m in merged:
            counts = m[3]
            best_cnt = max(counts.values())
            best_rule = max(k for k, v in counts.items() if v == best_cnt)
            ranges.append({"from": m[0], "to": m[1],
                           "limit": m[2], "rule": best_rule})
            total_open += m[1] - m[0] + 1

        # total open must exclude gap ports that are closed by default
        # (gap ports merged in are default-closed only if default is "close"; if default
        # is "open" gap ports wouldn't be merged). Count actual open ports:
        total_open = sum(1 for port in range(1, MAXP + 1) if is_open[port])

        out[proto] = {"open": total_open, "ranges": ranges}

    return out
