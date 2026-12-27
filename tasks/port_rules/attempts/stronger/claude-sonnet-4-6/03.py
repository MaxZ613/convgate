def solve(data):
    rules_raw = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    # Resolve protocol for each rule
    rules = []
    last_protocol = "any"
    for r in rules_raw:
        proto = r["protocol"]
        if proto is None:
            proto = last_protocol
        else:
            last_protocol = proto
        rules.append({
            "enabled": r["enabled"],
            "protocol": proto,
            "from": r["from"],
            "to": r["to"] if r["to"] is not None else r["from"],
            "action": r["action"],
            "limit": r["limit"],
            "final": r["final"],
            "number": len(rules) + 1
        })
    
    result = {}
    
    for protocol in ("tcp", "udp"):
        # For each port, determine (is_open, limit, deciding_rule, closed_by_rule)
        # port_info[port] = (open: bool, limit: int|None, rule: int, closed_by_rule: bool)
        
        port_open = [False] * 65536  # index 1..65535
        port_limit = [None] * 65536
        port_rule = [0] * 65536  # 0 = default
        port_closed_by_rule = [False] * 65536
        
        for port in range(1, 65536):
            # Simulate rules for this port
            decided_open = None  # None means undecided
            decided_rule = 0
            min_limit = None
            reset_happened = False
            
            current_open = None
            current_rule = 0
            current_min_limit = None
            
            for rule in rules:
                if not rule["enabled"]:
                    continue
                rproto = rule["protocol"]
                if rproto != "any" and rproto != protocol:
                    continue
                if not (rule["from"] <= port <= rule["to"]):
                    continue
                
                action = rule["action"]
                rnum = rule["number"]
                
                if action == "reset":
                    current_open = None
                    current_rule = 0
                    current_min_limit = None
                elif action == "open":
                    current_open = True
                    current_rule = rnum
                    lim = rule["limit"]
                    if lim is not None:
                        if current_min_limit is None:
                            current_min_limit = lim
                        else:
                            current_min_limit = min(current_min_limit, lim)
                elif action == "close":
                    current_open = False
                    current_rule = rnum
                    # limit tracking continues but doesn't matter for closed
                
                if rule["final"]:
                    break
            
            if current_open is True:
                port_open[port] = True
                port_limit[port] = current_min_limit
                port_rule[port] = current_rule
                port_closed_by_rule[port] = False
            elif current_open is False:
                port_open[port] = False
                port_rule[port] = current_rule
                port_closed_by_rule[port] = True
            else:
                # default
                port_open[port] = (default == "open")
                port_rule[port] = 0
                port_closed_by_rule[port] = False
        
        # Build initial ranges of consecutive open ports with same limit
        ranges = []
        p = 1
        while p <= 65535:
            if port_open[p]:
                start = p
                lim = port_limit[p]
                while p <= 65535 and port_open[p] and port_limit[p] == lim:
                    p += 1
                ranges.append({"from": start, "to": p - 1, "limit": lim})
            else:
                p += 1
        
        # Merge ranges with same limit if gap <= max_gap and all gap ports closed by default
        merged = True
        while merged:
            merged = False
            new_ranges = []
            i = 0
            while i < len(ranges):
                if i + 1 < len(ranges):
                    r1 = ranges[i]
                    r2 = ranges[i + 1]
                    if r1["limit"] == r2["limit"]:
                        gap_start = r1["to"] + 1
                        gap_end = r2["from"] - 1
                        gap_size = gap_end - gap_start + 1
                        if gap_size <= max_gap:
                            # Check all gap ports closed by default (not by rule)
                            all_default = all(
                                not port_closed_by_rule[gp] and not port_open[gp]
                                for gp in range(gap_start, gap_end + 1)
                            )
                            if all_default:
                                new_ranges.append({"from": r1["from"], "to": r2["to"], "limit": r1["limit"]})
                                i += 2
                                merged = True
                                continue
                new_ranges.append(ranges[i])
                i += 1
            ranges = new_ranges
        
        # For each range, find the rule that decided the most open ports
        final_ranges = []
        total_open = 0
        for rng in ranges:
            rule_counts = {}
            open_count = 0
            for port in range(rng["from"], rng["to"] + 1):
                if port_open[port]:
                    open_count += 1
                    rnum = port_rule[port]
                    rule_counts[rnum] = rule_counts.get(rnum, 0) + 1
            total_open += open_count
            # Find rule with max count, tie-break: highest number
            best_rule = max(rule_counts.keys(), key=lambda x: (rule_counts[x], x))
            final_ranges.append({
                "from": rng["from"],
                "to": rng["to"],
                "limit": rng["limit"],
                "rule": best_rule
            })
        
        result[protocol] = {"open": total_open, "ranges": final_ranges}
    
    return result
