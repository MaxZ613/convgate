def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    # Resolve protocol for each rule
    resolved_protocols = []
    for i, rule in enumerate(rules):
        proto = rule["protocol"]
        if proto is None:
            # Look back for previous rule's resolved protocol
            if i == 0:
                resolved_protocols.append("any")
            else:
                resolved_protocols.append(resolved_protocols[i-1])
        else:
            resolved_protocols.append(proto)
    
    # For each protocol, process ports
    results = {}
    for target_proto in ["tcp", "udp"]:
        # port_state[port] = (is_open: bool, limit: int|None, deciding_rule: int)
        # We'll compute for each port
        
        # For efficiency, process rules as intervals
        # But with 65535 ports and 100 rules, brute force is fine: 6.5M operations
        
        port_open = [False] * 65536  # index 1-65535
        port_limit = [None] * 65536
        port_rule = [0] * 65536  # 0 = default
        port_decided_by_rule = [False] * 65536  # True if any rule decided it
        port_closed_by_rule = [False] * 65536  # True if closed by a rule (not default)
        
        for port in range(1, 65536):
            # Process rules for this port
            current_open = None  # None means undecided
            current_limit = None
            current_rule = 0
            min_limit = None  # lowest limit from open rules read
            
            for i, rule in enumerate(rules):
                if not rule["enabled"]:
                    continue
                
                rp = resolved_protocols[i]
                if rp != "any" and rp != target_proto:
                    continue
                
                from_port = rule["from"]
                to_port = rule["to"] if rule["to"] is not None else rule["from"]
                
                if not (from_port <= port <= to_port):
                    continue
                
                # This rule applies
                action = rule["action"]
                rule_num = i + 1
                
                if action == "reset":
                    current_open = None
                    current_limit = None
                    current_rule = 0
                    min_limit = None
                elif action == "open":
                    current_open = True
                    current_rule = rule_num
                    lim = rule["limit"]
                    if lim is not None:
                        if min_limit is None or lim < min_limit:
                            min_limit = lim
                    current_limit = min_limit
                elif action == "close":
                    current_open = False
                    current_rule = rule_num
                
                if rule["final"]:
                    break
            
            if current_open is True:
                port_open[port] = True
                port_limit[port] = current_limit
                port_rule[port] = current_rule
                port_closed_by_rule[port] = False
            elif current_open is False:
                port_open[port] = False
                port_rule[port] = current_rule
                port_closed_by_rule[port] = True
            else:
                # default decides
                port_open[port] = (default == "open")
                port_rule[port] = 0
                port_closed_by_rule[port] = False
        
        # Build initial ranges of open ports with same limit
        ranges = []
        port = 1
        while port <= 65535:
            if port_open[port]:
                start = port
                lim = port_limit[port]
                while port <= 65535 and port_open[port] and port_limit[port] == lim:
                    port += 1
                end = port - 1
                ranges.append({"from": start, "to": end, "limit": lim})
            else:
                port += 1
        
        # Apply max_gap merging
        # Merge adjacent ranges with same limit if gap <= max_gap and all gap ports are closed-by-default
        if max_gap > 0 or True:  # always check
            merged = True
            while merged:
                merged = False
                new_ranges = []
                i = 0
                while i < len(ranges):
                    if i + 1 < len(ranges):
                        r1 = ranges[i]
                        r2 = ranges[i+1]
                        if r1["limit"] == r2["limit"]:
                            gap_start = r1["to"] + 1
                            gap_end = r2["from"] - 1
                            gap_size = gap_end - gap_start + 1
                            if gap_size <= max_gap:
                                # Check all gap ports are closed by default (not by rule)
                                all_default_closed = True
                                for gp in range(gap_start, gap_end + 1):
                                    if port_open[gp] or port_closed_by_rule[gp]:
                                        all_default_closed = False
                                        break
                                if all_default_closed:
                                    new_ranges.append({"from": r1["from"], "to": r2["to"], "limit": r1["limit"]})
                                    i += 2
                                    merged = True
                                    continue
                    new_ranges.append(ranges[i])
                    i += 1
                ranges = new_ranges
        
        # For each range, find the deciding rule
        final_ranges = []
        open_count = 0
        for r in ranges:
            # Count open ports per rule in this range
            rule_counts = {}
            for port in range(r["from"], r["to"] + 1):
                if port_open[port]:
                    open_count += 1
                    rn = port_rule[port]
                    rule_counts[rn] = rule_counts.get(rn, 0) + 1
            
            # Find rule with max count, ties broken by highest rule number
            best_rule = 0
            best_count = 0
            for rn, cnt in rule_counts.items():
                if cnt > best_count or (cnt == best_count and rn > best_rule):
                    best_rule = rn
                    best_count = cnt
            
            final_ranges.append({"from": r["from"], "to": r["to"], "limit": r["limit"], "rule": best_rule})
        
        results[target_proto] = {"open": open_count, "ranges": final_ranges}
    
    return results
