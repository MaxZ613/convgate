import json

def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    # Process each protocol
    result = {"tcp": process_protocol(rules, default, max_gap, "tcp"),
              "udp": process_protocol(rules, default, max_gap, "udp")}
    
    return result

def process_protocol(rules, default, max_gap, protocol):
    # For each port 1-65535, determine if it's open, its limit, and which rule decided it
    port_info = {}  # port -> {"open": bool, "limit": int or None, "rule": int}
    
    for port in range(1, 65536):
        port_info[port] = {"open": default == "open", "limit": None, "rule": 0, "rules_seen": []}
    
    finished = set()
    # Process rules in order
    for rule_idx, rule in enumerate(rules, 1):
        if not rule["enabled"]:
            continue
        
        # Determine protocol for this rule
        rule_protocol = rule["protocol"]
        if rule_protocol is None:
            # Look back to find the protocol
            rule_protocol = get_previous_protocol(rules, rule_idx - 1, protocol)
        
        # Check if this rule applies to our protocol
        if rule_protocol != "any" and rule_protocol != protocol:
            continue
        
        # Get port range
        from_port = rule["from"]
        to_port = rule["to"] if rule["to"] is not None else rule["from"]
        
        # Apply rule to each port in range
        for port in range(from_port, to_port + 1):
            if port in finished:
                continue
            if rule["action"] == "reset":
                port_info[port] = {"open": default == "open", "limit": None, "rule": 0, "rules_seen": []}
            else:
                # Track which rules have been seen for limit calculation
                if rule["action"] == "open":
                    port_info[port]["rules_seen"].append(rule_idx)
                    if rule["limit"] is not None:
                        if port_info[port]["limit"] is None:
                            port_info[port]["limit"] = rule["limit"]
                        else:
                            port_info[port]["limit"] = min(port_info[port]["limit"], rule["limit"])
                
                port_info[port]["open"] = rule["action"] == "open"
                port_info[port]["rule"] = rule_idx if rule["action"] in ["open", "close"] else port_info[port]["rule"]
            
            if rule.get("final", False):
                finished.add(port)
        
        # Check if we should stop processing rules for final
        if rule.get("final", False):
            # Mark that we've hit a final rule for this protocol
            pass
    
    # Recompute rule attribution for open ports
    for port in range(1, 65536):
        if port_info[port]["open"] and port_info[port]["rules_seen"]:
            # Find which rule decided this port by re-simulating
            port_info[port]["rule"] = find_deciding_rule(rules, port, protocol)
    
    # Build ranges
    open_ports = [p for p in range(1, 65536) if port_info[p]["open"]]
    
    if not open_ports:
        return {"open": 0, "ranges": []}
    
    ranges = []
    current_range_start = open_ports[0]
    current_range_end = open_ports[0]
    current_limit = port_info[open_ports[0]]["limit"]
    current_rule = port_info[open_ports[0]]["rule"]
    
    for i in range(1, len(open_ports)):
        port = open_ports[i]
        limit = port_info[port]["limit"]
        rule = port_info[port]["rule"]
        
        gap = port - current_range_end - 1
        
        # Check if we should merge (same limit and gap <= max_gap)
        if limit == current_limit and gap <= max_gap:
            # Check that ports in gap are closed by default, not by rule
            gap_ok = all(not port_info[p]["open"] and port_info[p]["rule"] == 0 
                        for p in range(current_range_end + 1, port))
            if gap_ok:
                current_range_end = port
                # Update rule if current rule contributes more
                current_rule = max(current_rule, rule)
                continue
        
        # Save current range
        ranges.append({"from": current_range_start, "to": current_range_end, 
                      "limit": current_limit, "rule": current_rule})
        current_range_start = port
        current_range_end = port
        current_limit = limit
        current_rule = rule
    
    ranges.append({"from": current_range_start, "to": current_range_end, 
                  "limit": current_limit, "rule": current_rule})
    
    for row in ranges:
        deciders = [port_info[p]["rule"] for p in range(row["from"], row["to"] + 1) if port_info[p]["open"]]
        row["rule"] = max(set(deciders), key=lambda number: (deciders.count(number), number))
    return {"open": len(open_ports), "ranges": ranges}

def get_previous_protocol(rules, current_idx, default_proto):
    for i in range(current_idx - 1, -1, -1):
        if rules[i]["enabled"]:
            p = rules[i]["protocol"]
            if p is not None:
                return p if p != "any" else "any"
    return "any"

def find_deciding_rule(rules, port, protocol):
    deciding_rule = 0
    for rule_idx, rule in enumerate(rules, 1):
        if not rule["enabled"]:
            continue
        
        rule_protocol = rule["protocol"]
        if rule_protocol is None:
            rule_protocol = get_previous_protocol(rules, rule_idx - 1, protocol)
        
        if rule_protocol != "any" and rule_protocol != protocol:
            continue
        
        from_port = rule["from"]
        to_port = rule["to"] if rule["to"] is not None else rule["from"]
        
        if from_port <= port <= to_port:
            if rule["action"] == "reset":
                deciding_rule = 0
            elif rule["action"] in ["open", "close"]:
                deciding_rule = rule_idx
            
            if rule.get("final", False):
                break
    
    return deciding_rule
