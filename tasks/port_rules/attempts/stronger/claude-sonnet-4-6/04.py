def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    # Resolve null protocols
    resolved_protocols = []
    for i, rule in enumerate(rules):
        p = rule["protocol"]
        if p is None:
            resolved_protocols.append(resolved_protocols[i-1] if i > 0 else "any")
        else:
            resolved_protocols.append(p)
    
    results = {}
    for proto in ["tcp", "udp"]:
        port_results = []
        
        for port in range(1, 65536):
            cur_open = None
            cur_limit = None
            cur_rule = 0
            
            for i, rule in enumerate(rules):
                rp = resolved_protocols[i]
                if rp != "any" and rp != proto:
                    continue
                if not rule["enabled"]:
                    continue
                r_from = rule["from"]
                r_to = rule["to"] if rule["to"] is not None else r_from
                if not (r_from <= port <= r_to):
                    continue
                
                action = rule["action"]
                rule_num = i + 1
                if action == "reset":
                    cur_open = None
                    cur_limit = None
                    cur_rule = 0
                elif action == "open":
                    cur_open = True
                    cur_rule = rule_num
                    lim = rule["limit"]
                    if lim is not None:
                        cur_limit = min(cur_limit, lim) if cur_limit is not None else lim
                elif action == "close":
                    cur_open = False
                    cur_rule = rule_num
                
                if rule["final"]:
                    break
            
            if cur_open is None:
                is_open = (default == "open")
                by_rule = False
                r_num = 0
                lim = None
            elif cur_open:
                is_open = True
                by_rule = True
                r_num = cur_rule
                lim = cur_limit
            else:
                is_open = False
                by_rule = True
                r_num = cur_rule
                lim = None
            
            port_results.append((is_open, lim, r_num, by_rule))
        
        open_count = sum(1 for p in port_results if p[0])
        
        # Build initial ranges (consecutive open ports with same limit)
        ranges = []
        i = 0
        n = len(port_results)
        while i < n:
            if port_results[i][0]:
                lim = port_results[i][1]
                j = i
                while j < n and port_results[j][0] and port_results[j][1] == lim:
                    j += 1
                ranges.append({"from": i+1, "to": j, "limit": lim, "ports": list(range(i, j))})
                i = j
            else:
                i += 1
        
        # Merge ranges across gaps
        changed = True
        while changed:
            changed = False
            new_ranges = []
            i = 0
            while i < len(ranges):
                if i + 1 < len(ranges) and ranges[i]["limit"] == ranges[i+1]["limit"]:
                    r1, r2 = ranges[i], ranges[i+1]
                    gap_size = r2["from"] - r1["to"] - 1
                    if gap_size <= max_gap:
                        # gap ports in 0-indexed: r1["to"] to r2["from"]-2
                        all_default = all(not port_results[gp][3] for gp in range(r1["to"], r2["from"]-1))
                        if all_default:
                            new_ranges.append({
                                "from": r1["from"],
                                "to": r2["to"],
                                "limit": r1["limit"],
                                "ports": r1["ports"] + r2["ports"]
                            })
                            i += 2
                            changed = True
                            continue
                new_ranges.append(ranges[i])
                i += 1
            ranges = new_ranges
        
        # Determine rule for each range
        final_ranges = []
        for r in ranges:
            rule_counts = {}
            for pi in r["ports"]:
                rn = port_results[pi][2]
                rule_counts[rn] = rule_counts.get(rn, 0) + 1
            best_rule = max(rule_counts, key=lambda rn: (rule_counts[rn], rn))
            final_ranges.append({
                "from": r["from"],
                "to": r["to"],
                "limit": r["limit"],
                "rule": best_rule
            })
        
        results[proto] = {"open": open_count, "ranges": final_ranges}
    
    return results
