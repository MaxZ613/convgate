import json
from collections import defaultdict

def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    # Process rules to determine protocol for each rule
    protocols = []
    for i, rule in enumerate(rules):
        if rule["protocol"] is not None:
            proto = rule["protocol"]
        else:
            # Find previous rule with non-null protocol
            proto = "any"
            for j in range(i - 1, -1, -1):
                if rules[j]["protocol"] is not None:
                    proto = rules[j]["protocol"]
                    break
        protocols.append(proto)
    
    result = {"tcp": {"open": 0, "ranges": []}, "udp": {"open": 0, "ranges": []}}
    
    for protocol in ["tcp", "udp"]:
        # Determine state of each port
        port_info = {}  # port -> (is_open, limit, deciding_rule)
        
        for port in range(1, 65536):
            action = default
            deciding_rule = 0
            seen_limits = []
            
            for i, rule in enumerate(rules):
                if not rule["enabled"]:
                    continue
                
                rule_proto = protocols[i]
                if rule_proto not in [protocol, "any"]:
                    continue
                
                port_from = rule["from"]
                port_to = rule["to"] if rule["to"] is not None else rule["from"]
                
                if not (port_from <= port <= port_to):
                    continue
                
                # Rule applies to this port
                if rule["action"] == "reset":
                    action = default
                    deciding_rule = 0
                    seen_limits = []
                else:
                    action = rule["action"]
                    deciding_rule = i + 1
                    if rule["action"] == "open" and rule["limit"] is not None:
                        seen_limits.append(rule["limit"])
                
                if rule.get("final", False):
                    break
            
            is_open = (action == "open")
            limit = min(seen_limits) if seen_limits else None
            port_info[port] = (is_open, limit, deciding_rule)
        
        # Build ranges
        open_ports = sorted([p for p in range(1, 65536) if port_info[p][0]])
        
        if not open_ports:
            continue
        
        ranges = []
        i = 0
        while i < len(open_ports):
            range_start = open_ports[i]
            range_limit = port_info[range_start][1]
            range_end = range_start
            rule_counts = defaultdict(int)
            rule_counts[port_info[range_start][2]] += 1
            
            j = i + 1
            while j < len(open_ports):
                next_port = open_ports[j]
                next_limit = port_info[next_port][1]
                
                if next_limit != range_limit:
                    break
                
                gap = next_port - range_end - 1
                if gap > max_gap:
                    break
                
                # Check gap: all ports must be closed by default
                gap_ok = True
                for p in range(range_end + 1, next_port):
                    if port_info[p][0] or (port_info[p][2] != 0):
                        gap_ok = False
                        break
                
                if not gap_ok:
                    break
                
                range_end = next_port
                rule_counts[port_info[next_port][2]] += 1
                j += 1
            
            # Find rule that decides most open ports
            deciding_rule = max(rule_counts.items(), key=lambda x: (x[1], x[0]))[0]
            
            open_count = sum(1 for p in range(range_start, range_end + 1) if port_info[p][0])
            
            ranges.append({
                "from": range_start,
                "to": range_end,
                "limit": range_limit,
                "rule": deciding_rule
            })
            
            result[protocol]["open"] += open_count
            i = j
        
        result[protocol]["ranges"] = ranges
    
    return result
