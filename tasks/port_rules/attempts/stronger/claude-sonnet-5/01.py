def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    N = 65536  # ports 1..65535
    
    # Resolve protocol for each rule (inheriting from previous)
    resolved_proto = [None] * len(rules)
    prev_proto = None
    for i, r in enumerate(rules):
        p = r.get("protocol")
        if p is None:
            p = prev_proto  # could be None -> any
        resolved_proto[i] = p
        prev_proto = p  # update regardless of enabled, per spec
    
    def protos_for(p):
        if p is None or p == "any":
            return ["tcp", "udp"]
        return [p]
    
    def process(protocol):
        # state per port: decided (bool), open(bool), limit_min, rule_num_that_decides, final_hit
        decided = [False] * (N)
        open_ = [False] * (N)
        limit_min = [None] * (N)
        deciding_rule = [0] * (N)
        final_done = [False] * (N)
        
        for idx, r in enumerate(rules):
            rule_num = idx + 1
            p = resolved_proto[idx]
            plist = protos_for(p)
            if protocol not in plist:
                continue
            if not r.get("enabled", True):
                continue
            
            frm = r["from"]
            to = r.get("to")
            if to is None:
                to = frm
            action = r["action"]
            limit = r.get("limit")
            final = r.get("final", False)
            
            lo = max(frm, 1)
            hi = min(to, 65535)
            if lo > hi:
                continue
            
            for port in range(lo, hi+1):
                if final_done[port]:
                    continue
                if action == "reset":
                    decided[port] = False
                    open_[port] = False
                    limit_min[port] = None
                    deciding_rule[port] = 0
                else:
                    if action == "open":
                        decided[port] = True
                        open_[port] = True
                        deciding_rule[port] = rule_num
                        if limit is not None:
                            if limit_min[port] is None:
                                limit_min[port] = limit
                            else:
                                limit_min[port] = min(limit_min[port], limit)
                    elif action == "close":
                        decided[port] = True
                        open_[port] = False
                        deciding_rule[port] = rule_num
                        # limit stays tracked but doesn't matter since closed
                
                if final:
                    final_done[port] = True
        
        # Apply default
        final_open = [False] * N
        final_limit = [None] * N
        final_rule = [0] * N
        decided_by_rule = [False] * N  # true if a rule (not default) decided it as open
        
        for port in range(1, 65536):
            if decided[port]:
                final_open[port] = open_[port]
                if open_[port]:
                    final_limit[port] = limit_min[port]
                    final_rule[port] = deciding_rule[port]
                    decided_by_rule[port] = True
            else:
                final_open[port] = (default == "open")
                if final_open[port]:
                    final_limit[port] = None
                    final_rule[port] = 0
                    decided_by_rule[port] = False
        
        return final_open, final_limit, final_rule, decided_by_rule
    
    def build_ranges(final_open, final_limit, final_rule, decided_by_rule):
        # First, form maximal segments of open ports with same limit (not yet joined by gaps)
        segments = []  # list of (from, to, limit)
        port = 1
        while port <= 65535:
            if not final_open[port]:
                port += 1
                continue
            start = port
            lim = final_limit[port]
            while port <= 65535 and final_open[port] and final_limit[port] == lim:
                port += 1
            segments.append([start, port-1, lim])
        
        # Now try to join segments across gaps
        # A gap between segments can be joined if:
        # - same limit
        # - gap size <= max_gap
        # - all ports in gap are closed AND decided by default (not by a rule)
        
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
                        gap_size = gap_end - gap_start + 1
                        if gap_size <= max_gap:
                            # check all gap ports closed and by default
                            ok = True
                            for gp in range(gap_start, gap_end+1):
                                if final_open[gp]:
                                    ok = False
                                    break
                                if decided_by_rule[gp] or (gp <= 65535 and False):
                                    # need to check if closed port was decided by a rule
                                    pass
                                # we need separate tracking for "closed decided by rule"
                            if ok:
                                # verify closed-by-rule using final_rule tracking separately
                                pass
                            if ok:
                                new_segments.append([s1[0], s2[1], s1[2]])
                                i += 2
                                merged = True
                                continue
                new_segments.append(segments[i])
                i += 1
            segments = new_segments
        
        return segments
    
    # Need better tracking: whether a closed port was decided by a rule (not default)
    def process2(protocol):
        decided = [False] * N
        open_ = [False] * N
        limit_min = [None] * N
        deciding_rule = [0] * N
        final_done = [False] * N
        
        for idx, r in enumerate(rules):
            rule_num = idx + 1
            p = resolved_proto[idx]
            plist = protos_for(p)
            if protocol not in plist:
                continue
            if not r.get("enabled", True):
                continue
            
            frm = r["from"]
            to = r.get("to")
            if to is None:
                to = frm
            action = r["action"]
            limit = r.get("limit")
            final = r.get("final", False)
            
            lo = max(frm, 1)
            hi = min(to, 65535)
            if lo > hi:
                continue
            
            for port in range(lo, hi+1):
                if final_done[port]:
                    continue
                if action == "reset":
                    decided[port] = False
                    open_[port] = False
                    limit_min[port] = None
                    deciding_rule[port] = 0
                else:
                    if action == "open":
                        decided[port] = True
                        open_[port] = True
                        deciding_rule[port] = rule_num
                        if limit is not None:
                            if limit_min[port] is None:
                                limit_min[port] = limit
                            else:
                                limit_min[port] = min(limit_min[port], limit)
                    elif action == "close":
                        decided[port] = True
                        open_[port] = False
                        deciding_rule[port] = rule_num
                
                if final:
                    final_done[port] = True
        
        final_open = [False] * N
        final_limit = [None] * N
        final_rule = [0] * N  # rule number deciding this port's state (0 if default)
        rule_decided_this_port = [False] * N  # True if some rule (not default) set the final state
        
        for port in range(1, 65536):
            if decided[port]:
                final_open[port] = open_[port]
                rule_decided_this_port[port] = True
                if open_[port]:
                    final_limit[port] = limit_min[port]
                    final_rule[port] = deciding_rule[port]
                else:
                    final_rule[port] = deciding_rule[port]
            else:
                final_open[port] = (default == "open")
                rule_decided_this_port[port] = False
                final_rule[port] = 0
                if final_open[port]:
                    final_limit[port] = None
        
        return final_open, final_limit, final_rule, rule_decided_this_port
    
    def build_ranges2(final_open, final_limit, final_rule, rule_decided_this_port):
        segments = []
        port = 1
        while port <= 65535:
            if not final_open[port]:
                port += 1
                continue
            start = port
            lim = final_limit[port]
            while port <= 65535 and final_open[port] and final_limit[port] == lim:
                port += 1
            segments.append([start, port-1, lim])
        
        changed = True
        while changed:
            changed = False
            new_segments = []
            i = 0
            while i < len(segments):
                if i+1 < len(segments):
                    s1 = segments[i]
                    s2 = segments[i+1]
                    if s1[2] == s2[2]:
                        gap_start = s1[1]+1
                        gap_end = s2[0]-1
                        gap_size = gap_end - gap_start + 1
                        if gap_size <= max_gap:
                            ok = True
                            for gp in range(gap_start, gap_end+1):
                                if final_open[gp] or rule_decided_this_port[gp]:
                                    ok = False
                                    break
                            if ok:
                                new_segments.append([s1[0], s2[1], s1[2]])
                                i += 2
                                changed = True
                                continue
                new_segments.append(segments[i])
                i += 1
            segments = new_segments
        
        # Now for each segment, determine the deciding rule number
        result_ranges = []
        total_open = 0
        for seg in segments:
            frm, to, lim = seg
            # count open ports per rule within [frm, to]
            counts = {}
            for port in range(frm, to+1):
                if final_open[port]:
                    total_open += 1
                    rn = final_rule[port] if rule_decided_this_port[port] else 0
                    counts[rn] = counts.get(rn, 0) + 1
            # find rule with max count, tie -> highest rule number
            best_rule = None
            best_count = -1
            for rn, cnt in counts.items():
                if cnt > best_count or (cnt == best_count and rn > best_rule):
                    best_count = cnt
                    best_rule = rn
            result_ranges.append({
                "from": frm, "to": to, "limit": lim, "rule": best_rule
            })
        
        return total_open, result_ranges
    
    result = {}
    for protocol in ["tcp", "udp"]:
        fo, fl, fr, rd = process2(protocol)
        total_open, ranges = build_ranges2(fo, fl, fr, rd)
        result[protocol] = {"open": total_open, "ranges": ranges}
    
    return result
