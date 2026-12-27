def solve(data):
    rules_in = data.get("rules", []) or []
    default_open = (data.get("default") == "open")
    max_gap = int(data.get("max_gap", 0))

    # Resolve protocols (null inherits from previous rule in list, regardless of enabled)
    resolved = []
    prev_proto = "any"
    for r in rules_in:
        p = r.get("protocol")
        if p is None:
            p = prev_proto
        prev_proto = p
        resolved.append((p, r))

    # Assign numbers 1.. in list order
    rules = []
    for idx, (p, r) in enumerate(resolved, start=1):
        rules.append({
            "num": idx,
            "enabled": bool(r.get("enabled")),
            "protocol": p,
            "from": int(r["from"]),
            "to": int(r["to"]) if r.get("to") is not None else int(r["from"]),
            "action": r.get("action"),
            "limit": r.get("limit"),
            "final": bool(r.get("final")),
        })

    MAXP = 65535

    def compute(proto):
        applicable = []
        for r in rules:
            if not r["enabled"]:
                continue
            if r["protocol"] == "any" or r["protocol"] == proto:
                applicable.append(r)

        # Per port state
        # state: decided (bool), is_open (bool), decider (rule num or 0), limit (min or None)
        state_open = [None] * (MAXP + 1)   # None = undecided, True/False
        state_decider = [0] * (MAXP + 1)
        state_limit = [None] * (MAXP + 1)
        stopped = [False] * (MAXP + 1)

        # Process per rule in order; each rule touches ports in its range unless stopped.
        for r in applicable:
            lo, hi = r["from"], r["to"]
            act = r["action"]
            lim = r["limit"]
            fin = r["final"]
            for port in range(lo, hi + 1):
                if stopped[port]:
                    continue
                if act == "reset":
                    state_open[port] = None
                    state_decider[port] = 0
                    state_limit[port] = None
                else:
                    if act == "open":
                        if lim is not None:
                            cur = state_limit[port]
                            if cur is None or lim < cur:
                                state_limit[port] = lim
                        state_open[port] = True
                    else:  # close
                        state_open[port] = False
                    state_decider[port] = r["num"]
                if fin:
                    stopped[port] = True

        # Final open/closed status and limit
        is_open = [False] * (MAXP + 1)
        limit_of = [None] * (MAXP + 1)
        decider_of = [0] * (MAXP + 1)
        for port in range(1, MAXP + 1):
            if state_open[port] is None:
                o = default_open
                decider_of[port] = 0
            else:
                o = state_open[port]
                decider_of[port] = state_decider[port]
            is_open[port] = o
            if o:
                limit_of[port] = state_limit[port]
            else:
                limit_of[port] = None

        # Build raw segments of open ports with same limit (None counts as its own)
        # Track, per open port, its limit and decider.
        segs = []  # each: [from, to, limit, deciders_count dict]
        cur = None
        for port in range(1, MAXP + 1):
            if not is_open[port]:
                cur = None
                continue
            lim = limit_of[port]
            if cur is not None and cur["limit"] == lim and cur["to"] == port - 1:
                cur["to"] = port
                cur["ports"].append(port)
            else:
                cur = {"from": port, "to": port, "limit": lim, "ports": [port]}
                segs.append(cur)

        # Merge across gaps: gap ports must be closed by default and not decided by a rule
        def is_default_gap(port):
            return (not is_open[port]) and state_open[port] is None and not default_open

        merged = []
        for s in segs:
            if merged:
                prev = merged[-1]
                gap_start = prev["to"] + 1
                gap_end = s["from"] - 1
                if prev["limit"] == s["limit"] and gap_start <= gap_end:
                    gap_len = gap_end - gap_start + 1
                    if gap_len <= max_gap and all(is_default_gap(p) for p in range(gap_start, gap_end + 1)):
                        prev["to"] = s["to"]
                        prev["ports"].extend(gap_range := list(range(gap_start, gap_end + 1)))
                        prev["ports"].extend(s["ports"])
                        continue
                elif prev["limit"] == s["limit"] and gap_start > gap_end:
                    # adjacent, but already handled by segs construction (same limit adjacency)
                    pass
            merged.append(s)

        out_ranges = []
        for m in merged:
            counts = {}
            for port in m["ports"]:
                d = decider_of[port]
                counts[d] = counts.get(d, 0) + 1
            best = None
            best_cnt = -1
            for d, c in counts.items():
                if c > best_cnt or (c == best_cnt and d > best):
                    best_cnt = c
                    best = d
            out_ranges.append({
                "from": m["from"],
                "to": m["to"],
                "limit": m["limit"],
                "rule": best,
            })

        total_open = sum(1 for p in range(1, MAXP + 1) if is_open[p])
        return {"open": total_open, "ranges": out_ranges}

    return {"tcp": compute("tcp"), "udp": compute("udp")}
