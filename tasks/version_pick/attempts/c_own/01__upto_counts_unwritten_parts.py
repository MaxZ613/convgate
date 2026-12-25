import json
from datetime import datetime

def solve(data):
    releases = data["releases"]
    limits = data["limits"]
    current = data["current"]
    today = datetime.strptime(data["today"], "%Y-%m-%d")
    wait = data["wait"]
    
    def parse_version(v):
        """Parse version string into (number_parts, stage, counter)"""
        if '-' in v:
            num_part, stage_part = v.split('-', 1)
        else:
            num_part = v
            stage_part = None
        
        parts = list(map(int, num_part.split('.')))
        while len(parts) < 4:
            parts.append(0)
        
        if stage_part is None:
            stage = None
            counter = 0
        else:
            # Extract stage name and counter
            stage = ''
            counter_str = ''
            for i, c in enumerate(stage_part):
                if c.isdigit():
                    counter_str = stage_part[i:]
                    stage = stage_part[:i]
                    break
            else:
                stage = stage_part
                counter_str = ''
            
            counter = int(counter_str) if counter_str else 1
        
        return (tuple(parts), stage, counter)
    
    def version_key(v):
        """Return comparison key for version"""
        num, stage, counter = v
        stage_order = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}
        return (num, stage_order.get(stage, -1), counter)
    
    def compare_versions(v1, v2):
        """Return -1 if v1 < v2, 0 if equal, 1 if v1 > v2"""
        k1, k2 = version_key(v1), version_key(v2)
        if k1 < k2:
            return -1
        elif k1 > k2:
            return 1
        return 0
    
    def is_unfinished(stage):
        return stage in ('preview', 'beta', 'rc')
    
    def check_limit(parsed_version, limit):
        limit_parsed = parse_version(limit["version"])
        kind = limit["kind"]
        
        if kind == "from":
            return compare_versions(parsed_version, limit_parsed) >= 0
        
        elif kind == "below":
            cmp = compare_versions(parsed_version, limit_parsed)
            if cmp < 0 and not (limit_parsed[1] is None and is_unfinished(parsed_version[1]) and parsed_version[0] == limit_parsed[0]):
                return True
            # If limit version has no stage and parsed is unfinished with same number
            if limit_parsed[1] is None and is_unfinished(parsed_version[1]):
                if parsed_version[0] == limit_parsed[0]:
                    return False
            return False
        
        elif kind == "upto":
            # Compare only the parts that are in limit_parsed
            limit_num = limit_parsed[0]
            # Count significant parts in limit
            sig_parts = 0
            for p in limit_num:
                if p != 0 or sig_parts > 0:
                    sig_parts += 1
            if sig_parts == 0:
                sig_parts = 1
            
            parsed_num = parsed_version[0][:sig_parts]
            limit_num_trimmed = limit_num[:sig_parts]
            return parsed_num <= limit_num_trimmed
        
        elif kind == "not":
            return compare_versions(parsed_version, limit_parsed) != 0
        
        return True
    
    def meets_all_limits(parsed_version, limits):
        for limit in limits:
            if not check_limit(parsed_version, limit):
                return False
        return True
    
    # Parse current version
    current_parsed = parse_version(current) if current else None
    
    # Determine which releases are on offer
    offered = []
    
    for release in releases:
        parsed = parse_version(release["version"])
        
        # Check all limits
        if not meets_all_limits(parsed, limits):
            continue
        
        # Check unfinished rule
        if is_unfinished(parsed[1]):
            has_unfinished_from = any(
                is_unfinished(parse_version(l["version"])[1]) and
                parse_version(l["version"])[0] == parsed[0]
                for l in limits if l["kind"] == "from"
            )
            if not has_unfinished_from:
                continue
        
        # Check withdrawn rule
        if release["withdrawn"]:
            if current_parsed is None or compare_versions(parsed, current_parsed) != 0:
                continue
        
        # Check wait rule
        if parsed[1] != 'fix':
            released = datetime.strptime(release["released"], "%Y-%m-%d")
            days_passed = (today - released).days
            if days_passed <= wait:
                continue
        
        offered.append((parsed, release))
    
    # Sort offered by version descending, then by build ascending for equal versions
    offered.sort(key=lambda x: (version_key(x[0]), -x[1]["build"]), reverse=True)
    
    # Determine the pick
    pick = None
    if offered:
        # Filter to versions >= current
        candidates = []
        for parsed, release in offered:
            if current_parsed is None or compare_versions(parsed, current_parsed) >= 0:
                candidates.append((parsed, release))
        
        if candidates:
            # Get lines (first part of number)
            lines = set(parsed[0][0] for parsed, _ in candidates)
            
            if current_parsed is not None:
                # Pick from lowest line
                chosen_line = min(lines)
            else:
                # Pick from highest line
                chosen_line = max(lines)
            
            # Filter to chosen line
            line_candidates = [(p, r) for p, r in candidates if p[0][0] == chosen_line]
            
            # Pick highest version, then highest build
            line_candidates.sort(key=lambda x: (version_key(x[0]), x[1]["build"]), reverse=True)
            pick = line_candidates[0][1]
    
    # Format output
    offered_list = [{"version": r["version"], "build": r["build"]} for _, r in offered]
    
    result = {
        "offered": offered_list,
        "pick": {"version": pick["version"], "build": pick["build"]} if pick else None
    }
    
    return result
