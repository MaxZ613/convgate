def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    resolved_protocols = []
    prev_proto = "any"
    for rule in rules:
        p = rule["protocol"]
        if p is None:
            p = prev_proto
        resolved_protocols.append(p)
        prev_proto = p
    
    result = {}
    for proto in ("tcp", "udp"):
        port_open = [False] * 65536
        port_limit = [None] * 65536
        port_rule = [0] * 65536
        port_closed_by_rule = [False] * 65536
        
        for port in range(1, 65536):
            decision = None
            min_lim = None
            deciding_rule = 0
            done = False
            
            for i, rule in enumerate(rules):
                if done:
                    break
                rproto = resolved_protocols[i]
                if rproto != "any" and rproto != proto:
                    continue
                if not rule["enabled"]:
                    continue
                frm = rule["from"]
                to = rule["to"] if rule["to"] is not None else frm
                if port < frm or port > to:
                    continue
                
                action = rule["action"]
                rule_num = i + 1
                is_final = rule["final"]
                
                if action == "reset":
                    decision = None
                    min_lim = None
                    deciding_rule = 0
                    if is_final:
                        done = True
                elif action == "open":
                    lim = rule["limit"]
                    if lim is not None:
                        min_lim = lim if min_lim is None else min(min_lim, lim)
                    decision = True
                    deciding_rule = rule_num
                    if is_final:
                        done = True
                elif action == "close":
                    decision = False
                    deciding_rule = rule_num
                    if is_final:
                        done = True
            
            if decision is True:
                port_open[port] = True
                port_limit[port] = min_lim
                port_rule[port] = deciding_rule
            elif decision is False:
                port_open[port] = False
                port_rule[port] = deciding_rule
                port_closed_by_rule[port] = True
            else:
                port_open[port] = (default == "open")
                port_rule[port] = 0
                port_closed_by_rule[port] = False
                port_limit[port] = None
        
        open_count = sum(1 for p in range(1, 65536) if port_open[p])
        
        segments = []
        p = 1
        while p <= 65535:
            if port_open[p]:
                lim = port_limit[p]
                seg_start = p
                rule_counts = {}
                r = port_rule[p]
                rule_counts[r] = rule_counts.get(r, 0) + 1
                p += 1
                while p <= 65535 and port_open[p] and port_limit[p] == lim:
                    r = port_rule[p]
                    rule_counts[r] = rule_counts.get(r, 0) + 1
                    p += 1
                segments.append([seg_start, p-1, lim, rule_counts])
            else:
                p += 1
        
        merged = []
        for seg in segments:
            if not merged:
                merged.append(seg)
            else:
                prev = merged[-1]
                if prev[2] == seg[2]:
                    gap_start = prev[1] + 1
                    gap_end = seg[0] - 1
                    gap_size = gap_end - gap_start + 1
                    if gap_size <= max_gap:
                        ok = all(
                            not port_open[gp] and not port_closed_by_rule[gp]
                            for gp in range(gap_start, gap_end + 1)
                        )
                        if ok:
                            merged_rc = dict(prev[3])
                            for k, v in seg[3].items():
                                merged_rc[k] = merged_rc.get(k, 0) + v
                            merged[-1] = [prev[0], seg[1], seg[2], merged_rc]
                            continue
                merged.append(seg)
        
        ranges = []
        for seg in merged:
            rc = seg[3]
            best_rule = max(rc.keys(), key=lambda r: (rc[r], r))
            ranges.append({"from": seg[0], "to": seg[1], "limit": seg[2], "rule": best_rule})
        
        result[proto] = {"open": open_count, "ranges": ranges}
    
    return result
