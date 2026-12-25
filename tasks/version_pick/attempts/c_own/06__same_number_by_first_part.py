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
        
        # Parse number parts
        num_parts = list(map(int, num_part.split('.')))
        while len(num_parts) < 4:
            num_parts.append(0)
        
        # Parse stage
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
        
        return (tuple(num_parts), stage_order[stage_name], stage_counter, stage_name, stage_part is None and stage_name is None)
    
    def version_key(v_str):
        num_parts, stage_order, counter, stage_name, is_finished = parse_version(v_str)
        return (num_parts, stage_order, counter)
    
    def versions_equal(v1_str, v2_str):
        return version_key(v1_str) == version_key(v2_str)
    
    def version_at_least(v_str, limit_str):
        return version_key(v_str) >= version_key(limit_str)
    
    def version_below(v_str, limit_str):
        return version_key(v_str) < version_key(limit_str)
    
    def get_number_parts(v_str):
        num_part = v_str.split('-')[0]
        parts = list(map(int, num_part.split('.')))
        while len(parts) < 4:
            parts.append(0)
        return parts
    
    def is_unfinished(v_str):
        _, _, _, stage_name, _ = parse_version(v_str)
        return stage_name in ['preview', 'beta', 'rc']
    
    # Check limits
    def meets_limits(release_version, limits):
        for limit in limits:
            kind = limit["kind"]
            limit_version = limit["version"]
            
            if kind == "from":
                if not version_at_least(release_version, limit_version):
                    return False
            elif kind == "below":
                if not version_below(release_version, limit_version):
                    return False
                if "-" not in limit_version:
                    limit_num = get_number_parts(limit_version)
                    release_num = get_number_parts(release_version)
                    if limit_num[:1] == release_num[:1] and is_unfinished(release_version):
                        return False
            elif kind == "upto":
                limit_parts = list(map(int, limit_version.split('.')))
                release_parts = get_number_parts(release_version)
                for i in range(len(limit_parts)):
                    if release_parts[i] > limit_parts[i]:
                        return False
                    if release_parts[i] < limit_parts[i]:
                        break
            elif kind == "not":
                if versions_equal(release_version, limit_version):
                    return False
        return True
    
    # Filter releases on offer
    offered = []
    for release in releases:
        v_str = release["version"]
        
        if not meets_limits(v_str, limits):
            continue
        
        # Check unfinished rule
        if is_unfinished(v_str):
            has_unfinished_from = any(
                is_unfinished(limit["version"]) and 
                get_number_parts(v_str)[:1] == get_number_parts(limit["version"])[:1]
                for limit in limits if limit["kind"] == "from"
            )
            if not has_unfinished_from:
                continue
        
        # Check withdrawn rule
        if release["withdrawn"] and (current is None or not versions_equal(v_str, current)):
            continue
        
        # Check wait rule
        if '-fix' not in v_str:
            released = datetime.strptime(release["released"], "%Y-%m-%d").date()
            days_passed = (today - released).days
            if days_passed <= wait:
                continue
        
        offered.append(release)
    
    # Sort offered
    offered.sort(key=lambda r: r["build"])
    offered.sort(key=lambda r: version_key(r["version"]), reverse=True)
    
    # Pick from releases not lower than current
    if current is None:
        candidates = offered
        pick_line = max([get_number_parts(r["version"])[0] for r in candidates], default=None) if candidates else None
    else:
        candidates = [r for r in offered if version_at_least(r["version"], current)]
        if candidates:
            pick_line = min([get_number_parts(r["version"])[0] for r in candidates])
        else:
            pick_line = None
    
    pick = None
    if pick_line is not None:
        line_candidates = [r for r in candidates if get_number_parts(r["version"])[0] == pick_line]
        if line_candidates:
            line_candidates.sort(key=lambda r: (version_key(r["version"]), r["build"]), reverse=True)
            pick = {"version": line_candidates[0]["version"], "build": line_candidates[0]["build"]}
    
    offered_output = [{"version": r["version"], "build": r["build"]} for r in offered]
    
    return {"offered": offered_output, "pick": pick}
