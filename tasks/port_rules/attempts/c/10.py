import json
from typing import Any

def solve(data: dict) -> dict:
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    # Process rules to handle null protocols
    processed_rules = []
    last_protocol = None
    for rule in rules:
        processed_rule = rule.copy()
        if rule["protocol"] is None:
            processed_rule["protocol"] = last_protocol if last_protocol else "any"
        else:
            last_protocol = rule["protocol"]
        processed_rules.append(processed_rule)
    
    # For each protocol, determine state of each port
    result = {"tcp": {"open": 0, "ranges": []}, "udp": {"open": 0, "ranges": []}}
    
    for protocol in ["tcp", "udp"]:
        port_states = {}  # port -> (is_open, limit, rule_num)
        
        for port in range(1, 65536):
            is_open = default == "open"
            limit = None
            deciding_rule = 0
            min_limit = None
            
            for rule_num, rule in enumerate(processed_rules, 1):
                if not rule["enabled"]:
                    continue
                
                rule_protocol = rule["protocol"]
                if rule_protocol not in ("any", protocol):
                    continue
                
                port_from = rule["from"]
                port_to = rule["to"] if rule["to"] is not None else rule["from"]
                
                if not (port_from <= port <= port_to):
                    continue
                
                # Rule applies to this port
                if rule["action"] == "reset":
                    is_open = default == "open"
                    min_limit = None
                    deciding_rule = 0
                elif rule["action"] in ("open", "close"):
                    is_open = rule["action"] == "open"
                    deciding_rule = rule_num
                    if rule["action"] == "open" and rule["limit"] is not None:
                        if min_limit is None:
                            min_limit = rule["limit"]
                        else:
                            min_limit = min(min_limit, rule["limit"])
                
                if rule["final"]:
                    break
            
            limit = min_limit
            port_states[port] = (is_open, limit, deciding_rule)
        
        # Count open ports and build ranges
        open_ports = [p for p in range(1, 65536) if port_states[p][0]]
        result[protocol]["open"] = len(open_ports)
        
        if not open_ports:
            continue
        
        # Build initial ranges (consecutive open ports with same limit)
        ranges = []
        current_range_start = open_ports[0]
        current_limit = port_states[open_ports[0]][1]
        
        for i in range(1, len(open_ports)):
            port = open_ports[i]
            limit = port_states[port][1]
            
            if port != open_ports[i-1] + 1 or limit != current_limit:
                # End current range
                ranges.append({
                    "from": current_range_start,
                    "to": open_ports[i-1],
                    "limit": current_limit,
                    "open_ports": set(range(current_range_start, open_ports[i-1] + 1))
                })
                current_range_start = port
                current_limit = limit
        
        # Add last range
        ranges.append({
            "from": current_range_start,
            "to": open_ports[-1],
            "limit": current_limit,
            "open_ports": set(range(current_range_start, open_ports[-1] + 1))
        })
        
        # Merge ranges with same limit and gap <= max_gap
        merged = True
        while merged:
            merged = False
            i = 0
            while i < len(ranges) - 1:
                if ranges[i]["limit"] == ranges[i+1]["limit"]:
                    gap = ranges[i+1]["from"] - ranges[i]["to"] - 1
                    if gap <= max_gap:
                        # Check if all ports in gap are closed by default (not by rule)
                        gap_ok = True
                        for p in range(ranges[i]["to"] + 1, ranges[i+1]["from"]):
                            if port_states[p][0]:  # Should be closed
                                gap_ok = False
                                break
                            # Check if any rule (not default) closed this port
                            if port_states[p][2] != 0:  # A rule decided it
                                gap_ok = False
                                break
                        
                        if gap_ok:
                            # Merge ranges
                            ranges[i]["to"] = ranges[i+1]["to"]
                            ranges[i]["open_ports"].update(ranges[i+1]["open_ports"])
                            ranges.pop(i+1)
                            merged = True
                            continue
                i += 1
        
        # Determine rule for each range
        for r in ranges:
            rule_counts = {}
            for port in r["open_ports"]:
                rule_num = port_states[port][2]
                rule_counts[rule_num] = rule_counts.get(rule_num, 0) + 1
            
            # Find rule with highest count, ties broken by highest rule number
            best_rule = max(rule_counts.keys(), key=lambda x: (rule_counts[x], x))
            r["rule"] = best_rule
            del r["open_ports"]
        
        result[protocol]["ranges"] = ranges
    
    return result
