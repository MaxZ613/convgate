def solve(data):
    rules_in = data.get("rules", []) or []
    default_open = (data.get("default") == "open")
    max_gap = data.get("max_gap", 0)

    # Resolve protocols (null inherits from previous rule, default any)
    resolved = []
    prev_proto = "any"
    for r in rules_in:
        p = r.get("protocol")
        if p is None:
            p = prev_proto
        prev_proto = p
        resolved.append((p, r))

    result = {}
    for proto in ("tcp", "udp"):
        # per-port state
        N = 65536
        # decision: None (undecided), 'open', 'close'
        dec = [None] * N
        limit = [None] * N   # min limit among open rules read (None = no limit so far)
        # Track which rule decided each port
        rule_of = [0] * N    # 0 = default
        final_stop = [False] * N

        for idx, (p, r) in enumerate(resolved):
            num = idx + 1
            if not r.get("enabled", True):
                continue
            if not (p == "any" or p == proto):
                continue
            lo = r["from"]
            hi = r["to"] if r.get("to") is not None else lo
            action = r.get("action")
            lim = r.get("limit")
            is_final = bool(r.get("final"))
            for port in range(lo, hi + 1):
                if final_stop[port]:
                    continue
                if action == "reset":
                    dec[port] = None
                    limit[port] = None
                    rule_of[port] = 0
                else:
                    if action == "open":
                        dec[port] = "open"
                        if lim is not None:
                            if limit[port] is None or lim < limit[port]:
                                limit[port] = lim
                    else:  # close
                        dec[port] = "close"
                    rule_of[port] = num
                if is_final:
                    final_stop[port] = True

        is_open = [False] * N
        for port in range(1, N):
            if dec[port] is None:
                is_open[port] = default_open
            else:
                is_open[port] = (dec[port] == "open")

        # Effective limit for open port
        def eff_limit(port):
            return limit[port] if is_open[port] else None

        # Build list of ports 1..65535 that are open with (limit, rule)
        open_total = 0
        ports_info = []  # (port, limit, rule)
        for port in range(1, N):
            if is_open[port]:
                open_total += 1
                ports_info.append((port, eff_limit(port), rule_of[port]))

        # Group into contiguous runs with same limit (over open ports, runs of consecutive port numbers)
        # Build initial ranges
        ranges = []  # dict: from,to,limit, counts per rule
        for port, lim, rul in ports_info:
            if ranges and ranges[-1]["to"] == port - 1 and ranges[-1]["limit"] == lim:
                ranges[-1]["to"] = port
                ranges[-1]["counts"][rul] = ranges[-1]["counts"].get(rul, 0) + 1
            else:
                ranges.append({"from": port, "to": port, "limit": lim,
                               "counts": {rul: 1}})

        # Merge across gaps
        merged = []
        for rg in ranges:
            if merged:
                prev = merged[-1]
                gap_start = prev["to"] + 1
                gap_end = rg["from"] - 1
                gap_len = gap_end - gap_start + 1
                if prev["limit"] == rg["limit"] and gap_len >= 0 and gap_len <= max_gap:
                    # Check gap ports are all closed by default and no rule decides them
                    ok = True
                    for port in range(gap_start, gap_end + 1):
                        if dec[port] is not None or is_open[port]:
                            ok = False
                            break
                    if ok:
                        prev["to"] = rg["to"]
                        for k, v in rg["counts"].items():
                            prev["counts"][k] = prev["counts"].get(k, 0) + v
                        # gap ports count for default (rule 0)
                        prev["counts"][0] = prev["counts"].get(0, 0) + 0  # gap has no open ports
                        continue
            merged.append(rg)

        out_ranges = []
        for rg in merged:
            # rule: most open ports decided; ties -> highest number; default = 0
            # Gap ports that are not open are not counted; open ports without rule count for 0
            best_rule = None
            best_count = -1
            for rul, cnt in rg["counts"].items():
                if cnt > best_count or (cnt == best_count and rul > best_rule):
                    best_count = cnt
                    best_rule = rul
            out_ranges.append({"from": rg["from"], "to": rg["to"],
                               "limit": rg["limit"], "rule": best_rule})

        result[proto] = {"open": open_total, "ranges": out_ranges}

    return result
