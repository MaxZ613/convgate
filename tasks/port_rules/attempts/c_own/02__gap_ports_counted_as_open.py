import json
from collections import defaultdict

def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    # Process rules to determine protocol for each rule
    protocols = []
    for i, rule in enumerate(rules):
        if rule["protocol"] is None:
            # Look back to find the protocol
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
    
    # For each protocol, determine open/closed ports and limits
    result = {}
    
    for protocol_target in ["tcp", "udp"]:
        # Track state for each port: (open/closed, limit, rule_number)
        port_state = {}  # port -> (is_open, limit, rule_num)
        closed_by_rule = set()
        
        for port in range(1, 65536):
            is_open = default == "open"
            limit = None
            rule_num = 0
            min_limit = None
            
            for rule_idx, rule in enumerate(rules):
                if not rule["enabled"]:
                    continue
                
                proto = protocols[rule_idx]
                applies = False
                
                if proto == "any" or proto == protocol_target:
                    from_port = rule["from"]
                    to_port = rule["to"] if rule["to"] is not None else rule["from"]
                    
                    if from_port <= port <= to_port:
                        applies = True
                
                if applies:
                    action = rule["action"]
                    
                    if action == "reset":
                        is_open = default == "open"
                        limit = None
                        rule_num = 0
                        min_limit = None
                    elif action == "open":
                        is_open = True
                        rule_num = rule_idx + 1
                        if rule["limit"] is not None:
                            if min_limit is None:
                                min_limit = rule["limit"]
                            else:
                                min_limit = min(min_limit, rule["limit"])
                        limit = min_limit
                    elif action == "close":
                        is_open = False
                        rule_num = rule_idx + 1
                    
                    if rule["final"]:
                        break
            
            if is_open:
                port_state[port] = (True, limit, rule_num)
            elif rule_num:
                closed_by_rule.add(port)
        
        # Build ranges
        ranges = []
        current_range = None
        
        for port in range(1, 65536):
            if port in port_state:
                is_open, limit, rule_num = port_state[port]
                
                if current_range is None:
                    current_range = {
                        "from": port,
                        "to": port,
                        "limit": limit,
                        "rule_counts": defaultdict(int),
                        "port_count": 1
                    }
                    current_range["rule_counts"][rule_num] = 1
                elif current_range["limit"] == limit:
                    # Check if we should merge with gap
                    if port - current_range["to"] - 1 <= max_gap:
                        # Check if all ports in gap are closed by default (not by rule)
                        gap_ok = True
                        for gap_port in range(current_range["to"] + 1, port):
                            if gap_port in closed_by_rule:
                                gap_ok = False
                                break
                        
                        if gap_ok:
                            # Merge with gap
                            for gap_port in range(current_range["to"] + 1, port):
                                current_range["port_count"] += 1
                            current_range["to"] = port
                            current_range["rule_counts"][rule_num] += 1
                            current_range["port_count"] += 1
                        else:
                            ranges.append(current_range)
                            current_range = {
                                "from": port,
                                "to": port,
                                "limit": limit,
                                "rule_counts": defaultdict(int),
                                "port_count": 1
                            }
                            current_range["rule_counts"][rule_num] = 1
                    else:
                        ranges.append(current_range)
                        current_range = {
                            "from": port,
                            "to": port,
                            "limit": limit,
                            "rule_counts": defaultdict(int),
                            "port_count": 1
                        }
                        current_range["rule_counts"][rule_num] = 1
                else:
                    ranges.append(current_range)
                    current_range = {
                        "from": port,
                        "to": port,
                        "limit": limit,
                        "rule_counts": defaultdict(int),
                        "port_count": 1
                    }
                    current_range["rule_counts"][rule_num] = 1
        
        if current_range is not None:
            ranges.append(current_range)
        
        # Count open ports and determine rule for each range
        open_count = 0
        final_ranges = []
        
        for r in ranges:
            open_count += r["port_count"]
            # Count open ports in range (not including gap)
            open_in_range = sum(1 for p in range(r["from"], r["to"] + 1) if p in port_state)
            
            # Find rule that decides most open ports
            max_count = 0
            best_rule = 0
            for rule_num, count in r["rule_counts"].items():
                if count > max_count or (count == max_count and rule_num > best_rule):
                    max_count = count
                    best_rule = rule_num
            
            # If no rule decided any (only default), best_rule stays 0
            if max_count == 0:
                best_rule = 0
            
            final_ranges.append({
                "from": r["from"],
                "to": r["to"],
                "limit": r["limit"],
                "rule": best_rule
            })
        
        result[protocol_target] = {
            "open": open_count,
            "ranges": final_ranges
        }
    
    return result
