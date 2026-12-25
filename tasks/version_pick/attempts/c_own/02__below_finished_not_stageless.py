from datetime import datetime
from dataclasses import dataclass

def solve(data):
    releases = data["releases"]
    limits = data["limits"]
    current = data["current"]
    today = datetime.strptime(data["today"], "%Y-%m-%d").date()
    wait = data["wait"]
    
    # Parse version string into comparable form
    def parse_version(v_str):
        if '-' in v_str:
            num_part, stage_part = v_str.split('-', 1)
        else:
            num_part = v_str
            stage_part = None
        
        num_parts = list(map(int, num_part.split('.')))
        while len(num_parts) < 4:
            num_parts.append(0)
        num_parts = tuple(num_parts[:4])
        
        stage_order = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}
        stage_name = None
        stage_counter = 1
        
        if stage_part:
            for stage_key in ['preview', 'beta', 'rc', 'fix']:
                if stage_part.startswith(stage_key):
                    stage_name = stage_key
                    remainder = stage_part[len(stage_key):]
                    if remainder:
                        stage_counter = int(remainder)
                    break
        
        return (num_parts, stage_order[stage_name], stage_name, stage_counter)
    
    def version_key(v_str):
        num_parts, stage_order, stage_name, stage_counter = parse_version(v_str)
        return (num_parts, stage_order, stage_counter)
    
    def is_unfinished(v_str):
        _, _, stage_name, _ = parse_version(v_str)
        return stage_name in ['preview', 'beta', 'rc']
    
    def version_equal(v1_str, v2_str):
        return version_key(v1_str) == version_key(v2_str)
    
    def version_at_least(v_str, limit_str):
        return version_key(v_str) >= version_key(limit_str)
    
    def version_below(v_str, limit_str):
        return version_key(v_str) < version_key(limit_str)
    
    def get_number_parts(v_str):
        num_part = v_str.split('-')[0]
        return list(map(int, num_part.split('.')))
    
    def check_limits(v_str):
        for limit in limits:
            kind = limit["kind"]
            limit_v = limit["version"]
            
            if kind == "from":
                if not version_at_least(v_str, limit_v):
                    return False
            elif kind == "below":
                if not version_below(v_str, limit_v):
                    return False
                limit_num_parts = get_number_parts(limit_v)
                if not is_unfinished(limit_v) and is_unfinished(v_str):
                    v_num_parts = get_number_parts(v_str)
                    if parse_version(v_str)[0] == parse_version(limit_v)[0]:
                        return False
            elif kind == "upto":
                limit_num_parts = get_number_parts(limit_v)
                v_num_parts = get_number_parts(v_str)
                if v_num_parts[:len(limit_num_parts)] > limit_num_parts:
                    return False
            elif kind == "not":
                if version_equal(v_str, limit_v):
                    return False
        
        return True
    
    # Filter releases on offer
    offered_releases = []
    
    for release in releases:
        v_str = release["version"]
        
        if not check_limits(v_str):
            continue
        
        # Check unfinished rule
        if is_unfinished(v_str):
            has_matching_from = False
            v_num_parts = tuple(get_number_parts(v_str))
            for limit in limits:
                if limit["kind"] == "from":
                    limit_num_parts = tuple(get_number_parts(limit["version"]))
                    if parse_version(v_str)[0] == parse_version(limit["version"])[0] and is_unfinished(limit["version"]):
                        has_matching_from = True
                        break
            if not has_matching_from:
                continue
        
        # Check withdrawn rule
        if release["withdrawn"]:
            if current is None or not version_equal(v_str, current):
                continue
        
        # Check wait rule
        if not any(s in v_str for s in ['preview', 'beta', 'rc', 'fix']):
            released = datetime.strptime(release["released"], "%Y-%m-%d").date()
            days_passed = (today - released).days
            if days_passed <= wait:
                continue
        else:
            # Check if it has stage 'fix'
            has_fix = '-fix' in v_str
            if not has_fix:
                released = datetime.strptime(release["released"], "%Y-%m-%d").date()
                days_passed = (today - released).days
                if days_passed <= wait:
                    continue
        
        offered_releases.append(release)
    
    # Sort offered releases: by version descending, then by build ascending
    offered_releases.sort(key=lambda r: (version_key(r["version"]), r["build"]), reverse=False)
    offered_releases.sort(key=lambda r: version_key(r["version"]), reverse=True)
    offered_releases_sorted = []
    for release in offered_releases:
        offered_releases_sorted.append(release)
    
    offered_list = [{"version": r["version"], "build": r["build"]} for r in offered_releases_sorted]
    
    # Determine pick
    pick = None
    
    # Filter releases for pick (version not lower than current)
    eligible = []
    for release in offered_releases:
        if current is None:
            eligible.append(release)
        else:
            if version_key(release["version"]) >= version_key(current):
                eligible.append(release)
    
    if eligible:
        # Group by line (first part of version number)
        lines = {}
        for release in eligible:
            line = get_number_parts(release["version"])[0]
            if line not in lines:
                lines[line] = []
            lines[line].append(release)
        
        # Pick from appropriate line
        if current is None:
            chosen_line = max(lines.keys())
        else:
            chosen_line = min(lines.keys())
        
        # From chosen line, pick highest version, then highest build
        candidates = lines[chosen_line]
        candidates.sort(key=lambda r: (version_key(r["version"]), r["build"]), reverse=True)
        pick_release = candidates[0]
        pick = {"version": pick_release["version"], "build": pick_release["build"]}
    
    return {"offered": offered_list, "pick": pick}
