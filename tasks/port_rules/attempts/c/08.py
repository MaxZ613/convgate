import json
from collections import defaultdict

def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    # Process rules to determine protocol for each rule
    protocols = []
    for i, rule in enumerate(rules):
        protocol = rule["protocol"]
        if protocol is None:
            # Look back to find the last non-None protocol
            for j in range(i - 1, -1, -1):
                if rules[j]["protocol"] is not None:
                    protocol = rules[j]["protocol"]
                    break
            if protocol is None:
                protocol = "any"
        protocols.append(protocol)
    
    # For each protocol, determine open/closed ports and their limits
    result = {"tcp": {"open": 0, "ranges": []}, "udp": {"open": 0, "ranges": []}}
    
    for proto in ["tcp", "udp"]:
        port_states = {}  # port -> (is_open, limit, rule_num)
        
        for port in range(1, 65536):
            is_open = None
            limit = None
            rule_num = 0
            seen_limits = []
            
            for rule_idx, rule in enumerate(rules):
                if not rule["enabled"]:
                    continue
                
                rule_proto = protocols[rule_idx]
                if rule_proto not in (proto, "any"):
                    continue
                
                port_from = rule["from"]
                port_to = rule["to"] if rule["to"] is not None else port_from
                
                if not (port_from <= port <= port_to):
                    continue
                
                action = rule["action"]
                
                if action == "reset":
                    is_open = None
                    limit = None
                    rule_num = 0
                    seen_limits = []
                elif action == "open":
                    is_open = True
                    rule_num = rule_idx + 1
                    if rule["limit"] is not None:
                        seen_limits.append(rule["limit"])
                    limit = min(seen_limits) if seen_limits else None
                elif action == "close":
                    is_open = False
                    rule_num = rule_idx + 1
                
                if rule["final"]:
                    break
            
            # Apply default if no rule decided
            if is_open is None:
                is_open = (default == "open")
                rule_num = 0
            
            port_states[port] = (is_open, limit, rule_num)
        
        # Build ranges
        open_ports = [p for p in range(1, 65536) if port_states[p][0]]
        
        if not open_ports:
            result[proto]["open"] = 0
            continue
        
        result[proto]["open"] = len(open_ports)
        
        # Merge ranges considering max_gap
        ranges_data = []
        i = 0
        while i < len(open_ports):
            range_start = open_ports[i]
            range_end = open_ports[i]
            limit_val = port_states[range_start][1]
            
            # Try to extend range with same limit
            while i + 1 < len(open_ports):
                next_port = open_ports[i + 1]
                if port_states[next_port][1] == limit_val:
                    # Check gap
                    gap = next_port - range_end - 1
                    if gap <= max_gap:
                        # Check all ports in gap are closed by default (not by rule)
                        can_merge = True
                        for gap_port in range(range_end + 1, next_port):
                            is_open_gap, _, rule_num_gap = port_states[gap_port]
                            if is_open_gap or rule_num_gap != 0:
                                can_merge = False
                                break
                        if can_merge:
                            range_end = next_port
                            i += 1
                            continue
                    break
                break
            
            # Determine which rule decided most ports in this range
            rule_counts = defaultdict(int)
            for port in range(range_start, range_end + 1):
                if port_states[port][0]:
                    rule_counts[port_states[port][2]] += 1
            
            best_rule = max(rule_counts.keys(), key=lambda r: (rule_counts[r], r))
            
            ranges_data.append({
                "from": range_start,
                "to": range_end,
                "limit": limit_val,
                "rule": best_rule
            })
            
            i += 1
        
        result[proto]["ranges"] = ranges_data
    
    return result
