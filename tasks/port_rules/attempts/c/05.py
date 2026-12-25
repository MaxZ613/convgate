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
            protocol = None
            for j in range(i - 1, -1, -1):
                if rules[j]["protocol"] is not None:
                    protocol = rules[j]["protocol"]
                    break
            if protocol is None:
                protocol = "any"
            protocols.append(protocol)
        else:
            protocols.append(rule["protocol"])
    
    # For each protocol, determine open/closed ports and limits
    result = {}
    
    for protocol_target in ["tcp", "udp"]:
        # Track state for each port: (open/closed, limit, rule_number)
        port_state = {}  # port -> (is_open, limit, rule_num)
        
        # Apply rules
        for port in range(1, 65536):
            current_open = None
            current_limit = None
            current_rule = 0
            reset_limit = None
            
            for rule_idx, rule in enumerate(rules):
                if not rule["enabled"]:
                    continue
                
                # Check if rule applies to this protocol
                rule_proto = protocols[rule_idx]
                if rule_proto != "any" and rule_proto != protocol_target:
                    continue
                
                # Check if rule applies to this port
                from_port = rule["from"]
                to_port = rule["to"] if rule["to"] is not None else rule["from"]
                if not (from_port <= port <= to_port):
                    continue
                
                # Apply the rule
                if rule["action"] == "reset":
                    current_open = None
                    current_limit = None
                    current_rule = 0
                    reset_limit = None
                elif rule["action"] == "open":
                    current_open = True
                    current_rule = rule_idx + 1
                    if rule["limit"] is not None:
                        if current_limit is None or rule["limit"] < current_limit:
                            current_limit = rule["limit"]
                    if reset_limit is None and rule["limit"] is not None:
                        reset_limit = rule["limit"]
                elif rule["action"] == "close":
                    current_open = False
                    current_rule = rule_idx + 1
                
                if rule["final"]:
                    break
            
            # Apply default if no rule decided
            if current_open is None:
                current_open = (default == "open")
                current_rule = 0
            
            port_state[port] = (current_open, current_limit, current_rule)
        
        # Build ranges
        ranges = []
        i = 1
        while i <= 65535:
            if port_state[i][0]:  # Port is open
                range_start = i
                range_limit = port_state[i][1]
                
                # Find end of range with same limit
                j = i + 1
                while j <= 65535 and port_state[j][0] and port_state[j][1] == range_limit:
                    j += 1
                
                # Check for gaps that can be bridged
                while j <= 65535:
                    gap_start = j
                    # Count closed ports
                    gap_size = 0
                    while j <= 65535 and not port_state[j][0]:
                        gap_size += 1
                        j += 1
                    
                    if j <= 65535 and port_state[j][0] and port_state[j][1] == range_limit and gap_size <= max_gap:
                        # Check if all gap ports are closed by default (not by rule)
                        all_default = all(port_state[p][2] == 0 for p in range(gap_start, gap_start + gap_size))
                        if all_default:
                            j += 1
                            while j <= 65535 and port_state[j][0] and port_state[j][1] == range_limit:
                                j += 1
                        else:
                            break
                    else:
                        break
                
                range_end = j - 1
                
                # Determine which rule decides the most ports in this range
                rule_counts = defaultdict(int)
                for port in range(range_start, range_end + 1):
                    if port_state[port][0]:
                        rule_counts[port_state[port][2]] += 1
                
                deciding_rule = max(rule_counts.keys(), key=lambda r: (rule_counts[r], r))
                
                ranges.append({
                    "from": range_start,
                    "to": range_end,
                    "limit": range_limit,
                    "rule": deciding_rule
                })
                
                i = range_end + 1
            else:
                i += 1
        
        # Count open ports
        open_count = sum(1 for port in range(1, 65536) if port_state[port][0])
        
        result[protocol_target] = {
            "open": open_count,
            "ranges": ranges
        }
    
    return result
