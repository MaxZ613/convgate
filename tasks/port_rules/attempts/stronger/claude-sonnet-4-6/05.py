def solve(data):
    rules_raw = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    # Resolve protocol for each rule (null inherits from previous)
    rules = []
    last_protocol = "any"
    for r in rules_raw:
        proto = r["protocol"]
        if proto is None:
            proto = last_protocol
        else:
            last_protocol = proto
        rules.append({**r, "_protocol": proto})
    
    result = {}
    for target_proto in ("tcp", "udp"):
        port_open = [False] * 65536
        port_limit = [None] * 65536
        port_rule = [0] * 65536
        port_decided_by_rule = [False] * 65536
        
        for port in range(1, 65536):
            state_open = None   # None = undecided
            state_rule = None
            state_min_limit = None
            
            for idx, r in enumerate(rules):
                rule_num = idx + 1
                rproto = r["_protocol"]
                if rproto != "any" and rproto != target_proto:
                    continue
                from_p = r["from"]
                to_p = r["to"] if r["to"] is not None else r["from"]
                if not (from_p <= port <= to_p):
                    continue
                if not r["enabled"]:
                    # disabled: applies to port range but does nothing
                    # final on disabled rule? Problem says disabled rules "do nothing else"
                    # so final doesn't trigger either
                    continue
                
                action = r["action"]
                final = r["final"]
                
                if action == "reset":
                    state_open = None
                    state_rule = None
                    state_min_limit = None
                elif action == "open":
                    state_open = True
                    state_rule = rule_num
                    limit = r["limit"]
                    if limit is not None:
                        if state_min_limit is None:
                            state_min_limit = limit
                        else:
                            state_min_limit = min(state_min_limit, limit)
                elif action == "close":
                    state_open = False
                    state_rule = rule_num
                
                if final:
                    break
            
            if state_open is True:
                port_open[port] = True
                port_limit[port] = state_min_limit
                port_rule[port] = state_rule
                port_decided_by_rule[port] = True
            elif state_open is False:
                port_open[port] = False
                port_decided_by_rule[port] = True
            else:
                port_open[port] = (default == "open")
                port_rule[port] = 0
                port_decided_by_rule[port] = False
        
        open_count = sum(1 for p in range(1, 65536) if port_open[p])
        
        # Build initial segments
        segments = []
        p = 1
        while p <= 65535:
            if port_open[p]:
                lim = port_limit[p]
                start = p
                rule_counts = {}
                while p <= 65535 and port_open[p] and port_limit[p] == lim:
                    r_num = port_rule[p]
                    rule_counts[r_num] = rule_counts.get(r_num, 0) + 1
                    p += 1
                end = p - 1
                best_rule = max(rule_counts.keys(), key=lambda x: (rule_counts[x], x))
                segments.append({
                    "from": start, "to": end, "limit": lim,
                    "rule": best_rule, "rule_counts": rule_counts
                })
            else:
                p += 1
        
        # Merge segments with max_gap (single left-to-right pass)
        if segments:
            merged = [dict(segments[0])]
            for i in range(1, len(segments)):
                prev = merged[-1]
                curr = segments[i]
                if prev["limit"] == curr["limit"]:
                    gap_start = prev["to"] + 1
                    gap_end = curr["from"] - 1
                    gap_size = gap_end - gap_start + 1  # could be 0 if adjacent
                    if gap_size <= max_gap:
                        # Check gap ports closed by default
                        gap_ok = all(
                            not port_open[gp] and not port_decided_by_rule[gp]
                            for gp in range(gap_start, gap_end + 1)
                        )
                        if gap_ok:
                            combined_counts = dict(prev["rule_counts"])
                            for k, v in curr["rule_counts"].items():
                                combined_counts[k] = combined_counts.get(k, 0) + v
                            best_rule = max(combined_counts.keys(), key=lambda x: (combined_counts[x], x))
                            merged[-1] = {
                                "from": prev["from"], "to": curr["to"],
                                "limit": prev["limit"], "rule": best_rule,
                                "rule_counts": combined_counts
                            }
                            continue
                merged.append(dict(curr))
            segments = merged
        
        ranges = [{"from": s["from"], "to": s["to"], "limit": s["limit"], "rule": s["rule"]}
                  for s in segments]
        result[target_proto] = {"open": open_count, "ranges": ranges}
    
    return result
