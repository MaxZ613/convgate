def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    n = len(rules)
    # resolve protocol for each rule (considering null propagation through enabled/disabled too)
    protos = [None]*n
    for i, r in enumerate(rules):
        p = r.get("protocol")
        if p is None:
            if i == 0:
                protos[i] = "any"
            else:
                protos[i] = protos[i-1]
        else:
            protos[i] = p
    
    NPORTS = 65535
    
    def process(proto_name):
        # decision[port] = (action, rule_num) or None
        # limit[port] = current min limit or None
        # rule_for_limit tracking not needed separately
        decision = [None]*(NPORTS+1)  # index 1..65535
        limit = [None]*(NPORTS+1)
        has_limit = [False]*(NPORTS+1)
        final_hit = [False]*(NPORTS+1)
        
        for i, r in enumerate(rules):
            if not r.get("enabled", True):
                continue
            rp = protos[i]
            if rp != "any" and rp != proto_name:
                continue
            frm = r["from"]
            to = r["to"]
            if to is None:
                to = frm
            action = r["action"]
            rule_num = i+1
            lim = r.get("limit")
            is_final = r.get("final", False)
            
            lo = max(frm, 1)
            hi = min(to, NPORTS)
            if lo > hi:
                continue
            
            for port in range(lo, hi+1):
                if final_hit[port]:
                    continue
                if action == "reset":
                    decision[port] = None
                    limit[port] = None
                    has_limit[port] = False
                else:
                    decision[port] = (action, rule_num)
                    if action == "open" and lim is not None:
                        if not has_limit[port]:
                            limit[port] = lim
                            has_limit[port] = True
                        else:
                            if lim < limit[port]:
                                limit[port] = lim
                if is_final:
                    final_hit[port] = True
        
        # determine open/closed and limit and rule for each port
        is_open = [False]*(NPORTS+1)
        port_limit = [None]*(NPORTS+1)
        port_rule = [0]*(NPORTS+1)
        decided_by_rule = [False]*(NPORTS+1)  # true if a rule decided (not default)
        
        for port in range(1, NPORTS+1):
            d = decision[port]
            if d is None:
                # default
                if default == "open":
                    is_open[port] = True
                    port_limit[port] = None  # default open has no limit info from rules... but could have limit from earlier open rules before being reset? No - decision None means nothing decided (never set or reset last)
                    port_rule[port] = 0
                    decided_by_rule[port] = False
                else:
                    is_open[port] = False
            else:
                action, rule_num = d
                if action == "open":
                    is_open[port] = True
                    port_limit[port] = limit[port] if has_limit[port] else None
                    port_rule[port] = rule_num
                    decided_by_rule[port] = True
                else:
                    is_open[port] = False
        
        return is_open, port_limit, port_rule, decided_by_rule
    
    def build_ranges(is_open, port_limit, port_rule, decided_by_rule):
        # first group into raw segments of consecutive open ports with same limit
        segments = []  # (from, to, limit)
        port = 1
        while port <= NPORTS:
            if is_open[port]:
                start = port
                lim = port_limit[port]
                while port <= NPORTS and is_open[port] and port_limit[port] == lim:
                    port += 1
                segments.append([start, port-1, lim])
            else:
                port += 1
        
        # try merging segments across gaps
        merged = True
        while merged:
            merged = False
            new_segments = []
            i = 0
            while i < len(segments):
                if i+1 < len(segments):
                    s1 = segments[i]
                    s2 = segments[i+1]
                    if s1[2] == s2[2]:
                        gap_start = s1[1]+1
                        gap_end = s2[0]-1
                        gap_len = gap_end - gap_start + 1
                        if gap_len <= max_gap:
                            # check all gap ports are closed by default (not decided by rule)
                            ok = True
                            for p in range(gap_start, gap_end+1):
                                if is_open[p]:
                                    ok = False
                                    break
                                if decided_by_rule[p]:
                                    ok = False
                                    break
                            if ok:
                                new_segments.append([s1[0], s2[1], s1[2]])
                                i += 2
                                merged = True
                                continue
                new_segments.append(segments[i])
                i += 1
            segments = new_segments
        
        # now compute rule for each merged segment: most open ports decided, tie -> highest rule num
        result_ranges = []
        total_open = 0
        for seg in segments:
            frm, to, lim = seg
            counts = {}
            for p in range(frm, to+1):
                if is_open[p]:
                    total_open += 1
                    rn = port_rule[p]
                    counts[rn] = counts.get(rn, 0) + 1
            # pick rule: max count, tie highest rule number
            best_rule = None
            best_count = -1
            for rn, cnt in counts.items():
                if cnt > best_count or (cnt == best_count and rn > best_rule):
                    best_count = cnt
                    best_rule = rn
            result_ranges.append({
                "from": frm,
                "to": to,
                "limit": lim,
                "rule": best_rule if best_rule is not None else 0
            })
        
        return total_open, result_ranges
    
    result = {}
    for proto in ["tcp", "udp"]:
        is_open, port_limit, port_rule, decided_by_rule = process(proto)
        total_open, ranges = build_ranges(is_open, port_limit, port_rule, decided_by_rule)
        result[proto] = {"open": total_open, "ranges": ranges}
    
    return result
