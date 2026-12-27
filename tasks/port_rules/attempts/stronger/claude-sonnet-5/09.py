def solve(data):
    rules = data.get("rules", [])
    default = data["default"]
    max_gap = data["max_gap"]
    
    n_rules = len(rules)
    # resolve protocol inheritance
    resolved_proto = [None]*n_rules
    prev_proto = None
    for i, r in enumerate(rules):
        p = r.get("protocol")
        if p is None:
            p = prev_proto
        resolved_proto[i] = p if p is not None else "any"
        prev_proto = p  # note: prev_proto stays None-chain based on raw protocol field, not resolved
    
    def process(proto):
        N = 65535
        # decision: 0=undecided,1=open,2=close
        decision = [0]*(N+1)  # 1-indexed
        rule_num = [0]*(N+1)
        limit = [None]*(N+1)
        has_limit = [False]*(N+1)
        final_flag = [False]*(N+1)
        
        for idx, r in enumerate(rules):
            rnum = idx+1
            if not r.get("enabled", True):
                continue
            rproto = resolved_proto[idx]
            if rproto != "any" and rproto != proto:
                continue
            frm = r["from"]
            to = r.get("to")
            if to is None:
                to = frm
            action = r["action"]
            lim = r.get("limit")
            is_final = r.get("final", False)
            
            for port in range(frm, to+1):
                if port < 1 or port > N:
                    continue
                if final_flag[port]:
                    continue
                if action == "reset":
                    decision[port] = 0
                    rule_num[port] = 0
                    limit[port] = None
                    has_limit[port] = False
                else:
                    if action == "open":
                        decision[port] = 1
                        rule_num[port] = rnum
                        if lim is not None:
                            if not has_limit[port] or lim < limit[port]:
                                limit[port] = lim
                            has_limit[port] = True
                    elif action == "close":
                        decision[port] = 2
                        rule_num[port] = rnum
                if is_final:
                    final_flag[port] = True
        
        # final open/closed state
        is_open = [False]*(N+1)
        final_limit = [None]*(N+1)
        final_rule = [0]*(N+1)
        decided_by_rule = [False]*(N+1)  # true if a rule decided (not default)
        
        for port in range(1, N+1):
            if decision[port] == 0:
                if default == "open":
                    is_open[port] = True
                    final_limit[port] = None
                    final_rule[port] = 0
                    decided_by_rule[port] = False
                else:
                    is_open[port] = False
            else:
                if decision[port] == 1:
                    is_open[port] = True
                    final_limit[port] = limit[port] if has_limit[port] else None
                    final_rule[port] = rule_num[port]
                    decided_by_rule[port] = True
                else:
                    is_open[port] = False
        
        total_open = sum(1 for p in range(1, N+1) if is_open[p])
        
        # group into "segments" of same limit (open ports), first ignoring gaps
        # we need to build ranges considering gap merging
        
        # Build list of raw open segments (contiguous open ports with same limit)
        segments = []  # (start, end, limit)
        p = 1
        while p <= N:
            if is_open[p]:
                start = p
                lim = final_limit[p]
                q = p
                while q+1 <= N and is_open[q+1] and final_limit[q+1] == lim:
                    q += 1
                segments.append([start, q, lim])
                p = q+1
            else:
                p += 1
        
        # Now try to merge segments across gaps where gap is all closed-by-default, 
        # len <= max_gap, and same limit on both sides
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
                            # check all gap ports are closed and by default (not decided by rule)
                            ok = True
                            for gp in range(gap_start, gap_end+1):
                                if is_open[gp] or decided_by_rule[gp]:
                                    ok = False
                                    break
                            if ok:
                                new_segments.append([s1[0], s2[1], s1[2]])
                                merged = True
                                i += 2
                                continue
                new_segments.append(s1 if False else segments[i])
                i += 1
            segments = new_segments
        
        # For each final segment, determine deciding rule: 
        # count ports per rule number within segment (open ports decided by that rule within the segment range)
        # closed ports in the segment (due to gap merge) don't count towards open count but we need to count
        # per rule the number of OPEN ports they decide within segment
        ranges_out = []
        for seg in segments:
            s, e, lim = seg
            counts = {}
            for port in range(s, e+1):
                if is_open[port]:
                    rn = final_rule[port]
                    counts[rn] = counts.get(rn, 0) + 1
            # find best
            best_rule = None
            best_count = -1
            for rn, c in counts.items():
                if c > best_count or (c == best_count and rn > best_rule):
                    best_count = c
                    best_rule = rn
            ranges_out.append({"from": s, "to": e, "limit": lim, "rule": best_rule})
        
        return {"open": total_open, "ranges": ranges_out}
    
    tcp_result = process("tcp")
    udp_result = process("udp")
    
    return {"tcp": tcp_result, "udp": udp_result}
