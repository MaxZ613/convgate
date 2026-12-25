import json
from collections import defaultdict

def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    # Process each protocol
    result = {}
    for protocol in ["tcp", "udp"]:
        result[protocol] = process_protocol(rules, protocol, default, max_gap)
    
    return result

def process_protocol(rules, target_protocol, default, max_gap):
    # For each port, determine: open/closed, limit, and which rule decides it
    port_state = {}  # port -> {"open": bool, "limit": int or None, "rule": int}
    
    # Determine protocol for each rule (handle None values)
    rule_protocols = []
    current_protocol = "any"
    for rule in rules:
        if rule["protocol"] is not None:
            current_protocol = rule["protocol"]
        rule_protocols.append(current_protocol)
    
    # Process rules for each port
    for port in range(1, 65536):
        state = {"open": default == "open", "limit": None, "rule": 0, "limits_seen": []}
        
        for rule_idx, rule in enumerate(rules):
            if not rule["enabled"]:
                continue
            
            protocol = rule_protocols[rule_idx]
            if protocol != "any" and protocol != target_protocol:
                continue
            
            # Check if rule applies to this port
            port_to = rule["to"] if rule["to"] is not None else rule["from"]
            if not (rule["from"] <= port <= port_to):
                continue
            
            # Apply the rule
            action = rule["action"]
            if action == "reset":
                state = {"open": default == "open", "limit": None, "rule": 0, "limits_seen": []}
            elif action == "close":
                state["open"] = False
                state["rule"] = rule_idx + 1
            elif action == "open":
                state["open"] = True
                state["rule"] = rule_idx + 1
                if rule["limit"] is not None:
                    state["limits_seen"].append(rule["limit"])
            
            # Update limit: lowest of all seen limits
            if state["limits_seen"]:
                state["limit"] = min(state["limits_seen"])
            
            if rule["final"]:
                break
        
        if state["open"]:
            port_state[port] = {
                "open": True,
                "limit": state["limit"],
                "rule": state["rule"]
            }
        else:
            port_state[port] = {
                "open": False,
                "limit": None,
                "rule": state["rule"]
            }
    
    # Build ranges of open ports
    open_ports = [p for p in range(1, 65536) if port_state[p]["open"]]
    
    if not open_ports:
        return {"open": 0, "ranges": []}
    
    # Group consecutive ports with same limit
    ranges = []
    current_range_start = open_ports[0]
    current_range_end = open_ports[0]
    current_limit = port_state[open_ports[0]]["limit"]
    rule_counts = defaultdict(int)
    rule_counts[port_state[open_ports[0]]["rule"]] = 1
    
    for i in range(1, len(open_ports)):
        port = open_ports[i]
        limit = port_state[port]["limit"]
        rule = port_state[port]["rule"]
        
        gap = port - current_range_end - 1
        
        # Check if we should continue the range or start a new one
        if limit == current_limit and gap <= max_gap:
            # Check if gap is all default and no rules
            gap_ok = True
            for p in range(current_range_end + 1, port):
                if port_state[p]["rule"] != 0:  # A rule decided this port
                    gap_ok = False
                    break
            
            if gap_ok:
                # Extend range, filling gap
                for p in range(current_range_end + 1, port):
                    rule_counts[0] += 1  # default decides gap
                current_range_end = port
                rule_counts[rule] += 1
            else:
                # Start new range
                ranges.append({
                    "from": current_range_start,
                    "to": current_range_end,
                    "limit": current_limit,
                    "rule": max(rule_counts.keys(), key=lambda r: (rule_counts[r], r))
                })
                current_range_start = port
                current_range_end = port
                current_limit = limit
                rule_counts = defaultdict(int)
                rule_counts[rule] = 1
        else:
            # Start new range
            ranges.append({
                "from": current_range_start,
                "to": current_range_end,
                "limit": current_limit,
                "rule": max(rule_counts.keys(), key=lambda r: (rule_counts[r], r))
            })
            current_range_start = port
            current_range_end = port
            current_limit = limit
            rule_counts = defaultdict(int)
            rule_counts[rule] = 1
    
    # Add final range
    ranges.append({
        "from": current_range_start,
        "to": current_range_end,
        "limit": current_limit,
        "rule": max(rule_counts.keys(), key=lambda r: (rule_counts[r], r))
    })
    
    return {
        "open": len(open_ports),
        "ranges": ranges
    }
