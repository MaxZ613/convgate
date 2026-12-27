def solve(data):
    rules = data.get("rules", [])
    default = data["default"]
    max_gap = data["max_gap"]
    
    n = len(rules)
    # resolve protocol inheritance
    protos = [None]*n
    for i in range(n):
        r = rules[i]
        p = r.get("protocol")
        if p is None:
            # look back
            j = i-1
            while j >= 0 and protos[j] is None:
                j -= 1
            if j >= 0:
                p = protos[j]
            else:
                p = "any"
        protos[i] = p
    
    def process(proto_name):
        # decision per port: None = undecided, else dict with 'action','limit_list','rule'
        decided_action = [None]*(65536)  # index 1..65535
        decided_rule = [0]*65536
        limits = [[] for _ in range(65536)]  # list of (limit, ) - but we need min of limits from open rules read
        final_locked = [False]*65536
        
        for idx in range(n):
            r = rules[idx]
            rule_num = idx+1
            if not r.get("enabled", True):
                continue
            p = protos[idx]
            if p != "any" and p != proto_name:
                continue
            frm = r["from"]
            to = r.get("to")
            if to is None:
                to = frm
            action = r["action"]
            limit = r.get("limit")
            final = r.get("final", False)
            
            for port in range(frm, to+1):
                if final_locked[port]:
                    continue
                if action == "reset":
                    decided_action[port] = None
                    decided_rule[port] = 0
                    limits[port] = []
                else:
                    decided_action[port] = action
                    decided_rule[port] = rule_num
                    if action == "open" and limit is not None:
                        limits[port].append(limit)
                if final:
                    final_locked[port] = True
        
        # compute final state per port
        is_open = [False]*65536
        port_limit = [None]*65536
        port_rule = [0]*65536
        
        for port in range(1, 65536):
            act = decided_action[port]
            if act is None:
                act = default
                rule_for_port = 0
            else:
                rule_for_port = decided_rule[port]
            
            if act == "open":
                is_open[port] = True
                if limits[port]:
                    lim = min(limits[port])
                else:
                    lim = None
                port_limit[port] = lim
                port_rule[port] = rule_for_port
            else:
                is_open[port] = False
        
        return is_open, port_limit, port_rule
    
    def build_ranges(is_open, port_limit, port_rule, decided_action_was_default):
        # First, build initial segments of consecutive open ports with same limit
        segments = []  # each: [from, to, limit, dict of rule->count]
        port = 1
        while port <= 65535:
            if is_open[port]:
                start = port
                lim = port_limit[port]
                rule_counts = {}
                while port <= 65535 and is_open[port] and port_limit[port] == lim:
                    rc = port_rule[port]
                    rule_counts[rc] = rule_counts.get(rc, 0) + 1
                    port += 1
                segments.append([start, port-1, lim, rule_counts])
            else:
                port += 1
        
        # Now try to merge segments across gaps
        # Need: gap between consecutive segments, all ports in gap are closed by default (not by rule)
        # and gap size <= max_gap, and both segments have same limit
        
        merged = True
        while merged:
            merged = False
            new_segments = []
            i = 0
            while i < len(segments):
                if i+1 < len(segments):
                    s1 = segments[i]
                    s2 = segments[i+1]
                    gap_start = s1[1]+1
                    gap_end = s2[0]-1
                    gap_size = gap_end - gap_start + 1
                    if s1[2] == s2[2] and gap_size <= max_gap:
                        # check all gap ports closed by default
                        ok = True
                        for gp in range(gap_start, gap_end+1):
                            if is_open[gp]:
                                ok = False
                                break
                            # must be closed by default - need to check if decided_action was None
                            if not decided_action_was_default[gp]:
                                ok = False
                                break
                        if ok:
                            # merge s1 and s2
                            new_rule_counts = dict(s1[3])
                            for k,v in s2[3].items():
                                new_rule_counts[k] = new_rule_counts.get(k,0) + v
                            # the gap counts for default (rule 0) - but gap is closed, not open
                            # so gap doesn't add to open port counts for rule
                            merged_seg = [s1[0], s2[1], s1[2], new_rule_counts]
                            new_segments.append(merged_seg)
                            i += 2
                            merged = True
                            continue
                new_segments.append(segments[i])
                i += 1
            segments = new_segments
        
        ranges = []
        total_open = 0
        for seg in segments:
            frm, to, lim, rule_counts = seg
            total_open += (to - frm + 1) - sum(0 for _ in [])  # will recompute properly below
        
        # recompute open count properly: count of is_open in range
        total_open = 0
        for port in range(1, 65536):
            if is_open[port]:
                total_open += 1
        
        out_ranges = []
        for seg in segments:
            frm, to, lim, rule_counts = seg
            # find best rule: highest count, tie -> highest number
            best_rule = None
            best_count = -1
            for rn, cnt in rule_counts.items():
                if cnt > best_count or (cnt == best_count and rn > best_rule):
                    best_count = cnt
                    best_rule = rn
            out_ranges.append({"from": frm, "to": to, "limit": lim, "rule": best_rule})
        
        return total_open, out_ranges
    
    result = {}
    for proto_name in ["tcp", "udp"]:
        is_open, port_limit, port_rule = process(proto_name)
        
        # determine which ports were closed purely by default (no rule decided them)
        # need to redo tracking of decided_action to know if it was None (default) per port
        decided_action = [None]*65536
        decided_rule = [0]*65536
        final_locked = [False]*65536
        limits = [[] for _ in range(65536)]
        
        for idx in range(n):
            r = rules[idx]
            if not r.get("enabled", True):
                continue
            p = protos[idx]
            if p != "any" and p != proto_name:
                continue
            frm = r["from"]
            to = r.get("to")
            if to is None:
                to = frm
            action = r["action"]
            limit = r.get("limit")
            final = r.get("final", False)
            rule_num = idx+1
            
            for port in range(frm, to+1):
                if final_locked[port]:
                    continue
                if action == "reset":
                    decided_action[port] = None
                    decided_rule[port] = 0
                    limits[port] = []
                else:
                    decided_action[port] = action
                    decided_rule[port] = rule_num
                    if action == "open" and limit is not None:
                        limits[port].append(limit)
                if final:
                    final_locked[port] = True
        
        decided_by_default = [decided_action[p] is None for p in range(65536)]
        
        total_open, out_ranges = build_ranges(is_open, port_limit, port_rule, decided_by_default)
        result[proto_name] = {"open": total_open, "ranges": out_ranges}
    
    return result
