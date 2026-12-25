def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    # Determine protocol for each rule (handle None by looking back)
    protocols = []
    for i, rule in enumerate(rules):
        if rule["protocol"] is None:
            proto = None
            for j in range(i - 1, -1, -1):
                if rules[j]["protocol"] is not None:
                    proto = rules[j]["protocol"]
                    break
            if proto is None:
                proto = "any"
            protocols.append(proto)
        else:
            protocols.append(rule["protocol"])
    
    result = {"tcp": {"open": 0, "ranges": []}, "udp": {"open": 0, "ranges": []}}
    
    for protocol in ["tcp", "udp"]:
        port_info = {}  # port -> (open/closed, limit, deciding_rule)
        
        for port in range(1, 65536):
            state = default
            limits = []
            deciding_rule = 0
            
            for rule_idx, rule in enumerate(rules):
                if not rule["enabled"]:
                    continue
                
                rule_proto = protocols[rule_idx]
                if rule_proto != "any" and rule_proto != protocol:
                    continue
                
                port_from = rule["from"]
                port_to = rule["to"] if rule["to"] is not None else rule["from"]
                
                if port < port_from or port > port_to:
                    continue
                
                # Rule applies to this port
                if rule["action"] == "reset":
                    state = default
                    limits = []
                    deciding_rule = 0
                elif rule["action"] in ["open", "close"]:
                    state = rule["action"]
                    deciding_rule = rule_idx + 1
                    if rule["action"] == "open" and rule["limit"] is not None:
                        limits.append(rule["limit"])
                
                if rule["final"]:
                    break
            
            limit = min(limits) if limits else None
            port_info[port] = (state, limit, deciding_rule)
        
        # Build ranges
        ranges = []
        port = 1
        while port <= 65535:
            if port_info[port][0] == "open":
                range_start = port
                range_limit = port_info[port][1]
                rule_count = {port_info[port][2]: 1}
                
                port += 1
                while port <= 65535 and port_info[port][0] == "open" and port_info[port][1] == range_limit:
                    rule_count[port_info[port][2]] = rule_count.get(port_info[port][2], 0) + 1
                    port += 1
                
                range_end = port - 1
                
                # Try to merge with next range if within max_gap
                while port <= 65535:
                    gap_size = 0
                    gap_port = port
                    while gap_port <= 65535 and gap_size < max_gap:
                        if port_info[gap_port][0] == "open" and port_info[gap_port][1] == range_limit:
                            # Found matching range, merge
                            while gap_port <= 65535 and port_info[gap_port][0] == "open" and port_info[gap_port][1] == range_limit:
                                rule_count[port_info[gap_port][2]] = rule_count.get(port_info[gap_port][2], 0) + 1
                                range_end = gap_port
                                gap_port += 1
                            port = gap_port
                            break
                        elif port_info[gap_port][0] == "close" and port_info[gap_port][2] == 0:
                            gap_size += 1
                            gap_port += 1
                        else:
                            gap_size = max_gap + 1
                    else:
                        break
                
                best_rule = max(rule_count.items(), key=lambda x: (x[1], x[0]))[0]
                ranges.append({"from": range_start, "to": range_end, "limit": range_limit, "rule": best_rule})
            else:
                port += 1
        
        result[protocol]["open"] = sum(1 for p in range(1, 65536) if port_info[p][0] == "open")
        result[protocol]["ranges"] = ranges
    
    return result
