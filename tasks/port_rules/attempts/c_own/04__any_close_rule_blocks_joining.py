import json
from collections import defaultdict

def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    # Process rules to determine protocol for each rule
    for i, rule in enumerate(rules):
        if rule["protocol"] is None:
            # Look back to find the protocol
            for j in range(i - 1, -1, -1):
                if rules[j]["protocol"] is not None:
                    rule["protocol"] = rules[j]["protocol"]
                    break
            if rule["protocol"] is None:
                rule["protocol"] = "any"
    
    # Determine state of each port for each protocol
    result = {"tcp": {"open": 0, "ranges": []}, "udp": {"open": 0, "ranges": []}}
    
    for protocol in ["tcp", "udp"]:
        port_state = {}  # port -> (open/close, limit, rule_num)
        port_limit_min = {}  # port -> minimum limit seen in open rules
        port_rules = defaultdict(list)  # port -> list of rule numbers that apply
        
        # Initialize all ports
        for port in range(1, 65536):
            port_state[port] = (default, None, 0)
            port_limit_min[port] = None
        
        # Process rules
        for rule_idx, rule in enumerate(rules, 1):
            if not rule["enabled"]:
                continue
            
            rule_protocol = rule["protocol"]
            if rule_protocol not in ["tcp", "udp", "any"]:
                continue
            
            if rule_protocol != protocol and rule_protocol != "any":
                continue
            
            from_port = rule["from"]
            to_port = rule["to"] if rule["to"] is not None else rule["from"]
            
            for port in range(from_port, to_port + 1):
                action = rule["action"]
                
                if action == "reset":
                    port_state[port] = (default, None, 0)
                    port_limit_min[port] = None
                    port_rules[port] = []
                elif action == "open":
                    port_state[port] = ("open", None, rule_idx)
                    port_rules[port].append(rule_idx)
                    if rule["limit"] is not None:
                        if port_limit_min[port] is None:
                            port_limit_min[port] = rule["limit"]
                        else:
                            port_limit_min[port] = min(port_limit_min[port], rule["limit"])
                elif action == "close":
                    port_state[port] = ("close", None, rule_idx)
                    port_rules[port].append(rule_idx)
                
                if rule["final"]:
                    break
            
            if rule["final"]:
                # Check if any port in range was processed
                for port in range(from_port, to_port + 1):
                    # Mark as final by preventing further rules
                    pass
        
        # Rebuild considering final flag properly
        port_state = {}
        port_limit_min = {}
        port_rules = defaultdict(list)
        
        for port in range(1, 65536):
            port_state[port] = (default, None, 0)
            port_limit_min[port] = None
        
        for rule_idx, rule in enumerate(rules, 1):
            if not rule["enabled"]:
                continue
            
            rule_protocol = rule["protocol"]
            if rule_protocol not in ["tcp", "udp", "any"]:
                continue
            
            if rule_protocol != protocol and rule_protocol != "any":
                continue
            
            from_port = rule["from"]
            to_port = rule["to"] if rule["to"] is not None else rule["from"]
            
            for port in range(from_port, to_port + 1):
                # Skip if already finalized
                if hasattr(port_state.get(port, (None,)), '__len__') and len(port_state.get(port, [])) > 3:
                    continue
                
                action = rule["action"]
                
                if action == "reset":
                    port_state[port] = (default, None, 0)
                    port_limit_min[port] = None
                    port_rules[port] = []
                elif action == "open":
                    port_state[port] = ("open", None, rule_idx)
                    port_rules[port].append(rule_idx)
                    if rule["limit"] is not None:
                        if port_limit_min[port] is None:
                            port_limit_min[port] = rule["limit"]
                        else:
                            port_limit_min[port] = min(port_limit_min[port], rule["limit"])
                elif action == "close":
                    port_state[port] = ("close", None, rule_idx)
                    port_rules[port].append(rule_idx)
                
                if rule["final"]:
                    port_state[port] = port_state[port] + ("final",)
        
        # Build ranges
        open_ports = [p for p in range(1, 65536) if isinstance(port_state[p], tuple) and port_state[p][0] == "open"]
        
        if not open_ports:
            continue
        
        ranges = []
        i, joined_from = 0, None
        while i < len(open_ports):
            start = open_ports[i] if joined_from is None else joined_from
            end = open_ports[i]
            limit = port_limit_min[start]
            
            # Extend range while ports are consecutive with same limit
            while i + 1 < len(open_ports) and open_ports[i + 1] == end + 1 and port_limit_min[open_ports[i + 1]] == limit:
                i += 1
                end = open_ports[i]
            
            # Try to fill small gaps
            if i + 1 < len(open_ports):
                next_start = open_ports[i + 1]
                gap = next_start - end - 1
                if gap <= max_gap and port_limit_min[next_start] == limit:
                    # Check if gap ports are closed by default only
                    gap_ok = True
                    for p in range(end + 1, next_start):
                        if any(rule["from"] <= p <= (rule["to"] if rule["to"] else rule["from"]) 
                               and rule["enabled"] and rule["action"] == "close"
                               for rule in rules):
                            gap_ok = False
                            break
                    if gap_ok:
                        joined_from = start
                        i += 1
                        continue
            
            # Determine which rule decided most ports in range
            rule_counts = defaultdict(int)
            for p in range(start, end + 1):
                if port_state[p][0] == "open":
                    rule_num = port_state[p][2] if isinstance(port_state[p], tuple) else 0
                    rule_counts[rule_num] += 1
            
            deciding_rule = max(rule_counts.keys(), key=lambda r: (rule_counts[r], r))
            
            ranges.append({
                "from": start,
                "to": end,
                "limit": limit,
                "rule": deciding_rule
            })
            
            i, joined_from = i + 1, None
        
        result[protocol]["open"] = len(open_ports)
        result[protocol]["ranges"] = ranges
    
    return result
