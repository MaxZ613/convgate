import json
from typing import Any

def solve(data: dict) -> dict:
    rules = data["rules"]
    default_action = data["default"]
    max_gap = data["max_gap"]
    
    # Process rules to fill in null protocols
    for i in range(len(rules)):
        if rules[i]["protocol"] is None:
            # Find the protocol from the previous rule
            for j in range(i - 1, -1, -1):
                if rules[j]["protocol"] is not None:
                    rules[i]["protocol"] = rules[j]["protocol"]
                    break
            if rules[i]["protocol"] is None:
                rules[i]["protocol"] = "any"
    
    def process_protocol(protocol: str) -> dict:
        # Determine which ports are open/closed and by which rule
        port_state = {}  # port -> (action, rule_num, limit)
        port_limits = {}  # port -> list of limits from open rules
        
        for port in range(1, 65536):
            port_state[port] = ("default", 0, None)
            port_limits[port] = []
        
        for rule_idx, rule in enumerate(rules, 1):
            if not rule["enabled"]:
                continue
            
            rule_protocol = rule["protocol"]
            if rule_protocol != "any" and rule_protocol != protocol:
                continue
            
            from_port = rule["from"]
            to_port = rule["to"] if rule["to"] is not None else rule["from"]
            
            for port in range(from_port, to_port + 1):
                action = rule["action"]
                
                if action == "reset":
                    port_state[port] = ("default", 0, None)
                    port_limits[port] = []
                elif action in ("open", "close"):
                    port_state[port] = (action, rule_idx, None)
                    if action == "open" and rule["limit"] is not None:
                        port_limits[port].append(rule["limit"])
                
                if rule["final"]:
                    break
        
        # Apply default action to ports still in default state
        for port in range(1, 65536):
            if port_state[port][0] == "default":
                port_state[port] = (default_action, 0, None)
        
        # Calculate effective limits
        for port in range(1, 65536):
            if port_state[port][0] == "open" and port_limits[port]:
                effective_limit = min(port_limits[port])
            else:
                effective_limit = None
            
            action, rule_num, _ = port_state[port]
            port_state[port] = (action, rule_num, effective_limit)
        
        # Build ranges
        open_ports = []
        for port in range(1, 65536):
            if port_state[port][0] == "open":
                open_ports.append(port)
        
        if not open_ports:
            return {"open": 0, "ranges": []}
        
        # Group consecutive ports with same limit
        ranges = []
        current_range_start = open_ports[0]
        current_range_end = open_ports[0]
        current_limit = port_state[open_ports[0]][2]
        current_rules = {port_state[open_ports[0]][1]: 1}
        
        for i in range(1, len(open_ports)):
            port = open_ports[i]
            limit = port_state[port][2]
            rule_num = port_state[port][1]
            
            # Check if we can extend current range
            gap = port - current_range_end - 1
            if limit == current_limit and gap <= max_gap:
                # Check if gap is all defaults
                gap_all_default = all(
                    port_state[p][1] == 0 for p in range(current_range_end + 1, port)
                )
                if gap_all_default:
                    current_range_end = port
                    current_rules[rule_num] = current_rules.get(rule_num, 0) + 1
                    continue
            
            # Save current range
            deciding_rule = max(current_rules, key=lambda r: (current_rules[r], r))
            ranges.append({
                "from": current_range_start,
                "to": current_range_end,
                "limit": current_limit,
                "rule": deciding_rule
            })
            
            current_range_start = port
            current_range_end = port
            current_limit = limit
            current_rules = {rule_num: 1}
        
        # Add final range
        deciding_rule = max(current_rules, key=lambda r: (current_rules[r], r))
        ranges.append({
            "from": current_range_start,
            "to": current_range_end,
            "limit": current_limit,
            "rule": deciding_rule
        })
        
        return {"open": len(open_ports), "ranges": ranges}
    
    result = {
        "tcp": process_protocol("tcp"),
        "udp": process_protocol("udp")
    }
    
    return result
