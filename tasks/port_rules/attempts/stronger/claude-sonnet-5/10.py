def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    n_rules = len(rules)
    # resolve protocol for each rule (null -> previous rule's resolved protocol)
    resolved_proto = [None] * n_rules
    for i in range(n_rules):
        p = rules[i]["protocol"]
        if p is None:
            resolved_proto[i] = resolved_proto[i-1] if i > 0 else "any"
        else:
            resolved_proto[i] = p
    
    N = 65536  # ports 1..65535
    
    def process(protocol):
        # state per port: is_open (bool or None=undecided), limit_min, deciding_rule, final_hit
        is_open = [None] * N  # None, True, False
        limit_min = [None] * N
        deciding_rule = [0] * N  # 0 = default
        finalized = [False] * N
        decided_by_rule = [False]*N # has any rule applied (for gap check - "none by a rule")
        
        for idx in range(n_rules):
            rule = rules[idx]
            rnum = idx + 1
            if not rule["enabled"]:
                continue
            rproto = resolved_proto[idx]
            if rproto != "any" and rproto != protocol:
                continue
            frm = rule["from"]
            to = rule["to"]
            if to is None:
                to = frm
            action = rule["action"]
            limit = rule["limit"]
            final = rule["final"]
            
            for port in range(frm, to+1):
                if port < 1 or port > 65535:
                    continue
                if finalized[port]:
                    continue
                decided_by_rule[port] = True
                if action == "reset":
                    is_open[port] = None
                    limit_min[port] = None
                    deciding_rule[port] = 0
                elif action == "open":
                    is_open[port] = True
                    deciding_rule[port] = rnum
                    if limit is not None:
                        if limit_min[port] is None:
                            limit_min[port] = limit
                        else:
                            limit_min[port] = min(limit_min[port], limit)
                elif action == "close":
                    is_open[port] = False
                    deciding_rule[port] = rnum
                    # limit tracking continues even through close, but limit only set by open rules
                
                if final:
                    finalized[port] = True
        
        # apply default
        final_open = [False]*N
        final_limit = [None]*N
        final_rule = [0]*N
        for port in range(1, N):
            if is_open[port] is None:
                o = (default == "open")
                final_open[port] = o
                final_limit[port] = None
                final_rule[port] = 0
            else:
                final_open[port] = is_open[port]
                final_limit[port] = limit_min[port]
                final_rule[port] = deciding_rule[port]
        
        # determine if a port is "closed by default and none by a rule" for gap purposes
        gap_eligible = [False]*N
        for port in range(1, N):
            if (not final_open[port]) and (not decided_by_rule[port]):
                gap_eligible[port] = True
        
        return final_open, final_limit, final_rule, gap_eligible
    
    def build_ranges(final_open, final_limit, final_rule, gap_eligible):
        # first find maximal runs of open ports with same limit
        segments = []  # (from, to, limit, rule_counts dict)
        port = 1
        while port <= 65535:
            if not final_open[port]:
                port += 1
                continue
            start = port
            lim = final_limit[port]
            rule_counts = {}
            while port <= 65535 and final_open[port] and final_limit[port] == lim:
                r = final_rule[port]
                rule_counts[r] = rule_counts.get(r, 0) + 1
                port += 1
            end = port - 1
            segments.append([start, end, lim, rule_counts])
        
        # merge segments with same limit separated by short gap of gap_eligible ports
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
                        gap_start = s1[1] + 1
                        gap_end = s2[0] - 1
                        gap_len = gap_end - gap_start + 1
                        if gap_len <= max_gap and all(gap_eligible[p] for p in range(gap_start, gap_end+1)):
                            # merge
                            new_from = s1[0]
                            new_to = s2[1]
                            new_limit = s1[2]
                            new_counts = dict(s1[3])
                            for r, c in s2[3].items():
                                new_counts[r] = new_counts.get(r, 0) + c
                            # the gap ports count for default (rule 0)
                            new_counts[0] = new_counts.get(0, 0) + gap_len
                            new_segments.append([new_from, new_to, new_limit, new_counts])
                            i += 2
                            merged = True
                            continue
                new_segments.append(segments[i])
                i += 1
            segments = new_segments
        
        ranges = []
        total_open = 0
        for s in segments:
            frm, to, lim, counts = s
            # count open ports in this range (excluding gap-filled closed ports, but gap ports aren't open)
            # we need actual open count - recompute from original open status within [frm,to]
            open_count = sum(1 for p in range(frm, to+1) if final_open[p])
            total_open += open_count
            # find best rule
            best_rule = None
            best_count = -1
            for r, c in counts.items():
                if c > best_count or (c == best_count and r > best_rule):
                    best_count = c
                    best_rule = r
            ranges.append({"from": frm, "to": to, "limit": lim, "rule": best_rule})
        
        return total_open, ranges
    
    result = {}
    for protocol in ["tcp", "udp"]:
        fo, fl, fr, ge = process(protocol)
        total_open, ranges = build_ranges(fo, fl, fr, ge)
        result[protocol] = {"open": total_open, "ranges": ranges}
    
    return result
