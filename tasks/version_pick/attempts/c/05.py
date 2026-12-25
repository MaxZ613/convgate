import json
from datetime import datetime, timedelta

def solve(data):
    releases = data["releases"]
    limits = data["limits"]
    current = data["current"]
    today = datetime.strptime(data["today"], "%Y-%m-%d").date()
    wait = data["wait"]
    
    def parse_version(v):
        """Parse version string into (number_tuple, stage, counter)"""
        if '-' in v:
            num_part, stage_part = v.split('-', 1)
        else:
            num_part = v
            stage_part = None
        
        # Parse number part
        parts = list(map(int, num_part.split('.')))
        while len(parts) < 4:
            parts.append(0)
        number_tuple = tuple(parts[:4])
        
        # Parse stage part
        stage = None
        counter = 1
        if stage_part:
            for stage_name in ['preview', 'beta', 'rc', 'fix']:
                if stage_part.startswith(stage_name):
                    stage = stage_name
                    counter_str = stage_part[len(stage_name):]
                    if counter_str:
                        counter = int(counter_str)
                    break
        
        return (number_tuple, stage, counter)
    
    def version_key(v):
        """Return comparison key for version"""
        number_tuple, stage, counter = parse_version(v)
        stage_order = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}
        return (number_tuple, stage_order[stage], counter)
    
    def versions_equal(v1, v2):
        """Check if two versions are equal"""
        return version_key(v1) == version_key(v2)
    
    def version_lower(v1, v2):
        """Check if v1 < v2"""
        return version_key(v1) < version_key(v2)
    
    def is_unfinished(v):
        """Check if version is unfinished (preview, beta, rc)"""
        _, stage, _ = parse_version(v)
        return stage in ['preview', 'beta', 'rc']
    
    def get_number_tuple(v):
        """Get number tuple from version"""
        num, _, _ = parse_version(v)
        return num
    
    def meets_limit(release_ver, limit):
        """Check if release meets a single limit"""
        kind = limit["kind"]
        limit_ver = limit["version"]
        
        if kind == "from":
            return not version_lower(release_ver, limit_ver)
        elif kind == "below":
            limit_num = get_number_tuple(limit_ver)
            release_num = get_number_tuple(release_ver)
            if not is_unfinished(limit_ver) and is_unfinished(release_ver):
                if release_num == limit_num:
                    return False
            return version_lower(release_ver, limit_ver)
        elif kind == "upto":
            limit_parts = list(map(int, limit_ver.split('.')))
            release_num = get_number_tuple(release_ver)
            limit_num = tuple(limit_parts + [0] * (4 - len(limit_parts)))
            release_trimmed = release_num[:len(limit_parts)]
            limit_trimmed = limit_num[:len(limit_parts)]
            return release_trimmed <= limit_trimmed
        elif kind == "not":
            return not versions_equal(release_ver, limit_ver)
        
        return True
    
    def is_on_offer(release):
        """Check if release is on offer"""
        version = release["version"]
        
        # Check all limits
        for limit in limits:
            if not meets_limit(version, limit):
                return False
        
        # Check unfinished rule
        if is_unfinished(version):
            has_unfinished_from = False
            for limit in limits:
                if limit["kind"] == "from" and is_unfinished(limit["version"]):
                    if get_number_tuple(version) == get_number_tuple(limit["version"]):
                        has_unfinished_from = True
                        break
            if not has_unfinished_from:
                return False
        
        # Check withdrawn rule
        if release["withdrawn"]:
            if current is None or not versions_equal(version, current):
                return False
        
        # Check wait rule
        _, stage, _ = parse_version(version)
        if stage != 'fix':
            released = datetime.strptime(release["released"], "%Y-%m-%d").date()
            days_passed = (today - released).days
            if days_passed <= wait:
                return False
        
        return True
    
    # Filter offerings
    offered = [r for r in releases if is_on_offer(r)]
    
    # Sort offered by version (highest first), then by build (lowest first)
    offered.sort(key=lambda r: (version_key(r["version"]), r["build"]), reverse=False)
    offered_sorted = sorted(offered, key=lambda r: version_key(r["version"]), reverse=True)
    offered_sorted_final = []
    for ver_key in sorted(set(version_key(r["version"]) for r in offered), reverse=True):
        same_ver = [r for r in offered if version_key(r["version"]) == ver_key]
        offered_sorted_final.extend(sorted(same_ver, key=lambda r: r["build"]))
    
    # Find pick
    pick = None
    if offered:
        candidates = offered
        if current is not None:
            candidates = [r for r in offered if not version_lower(r["version"], current)]
        
        if candidates:
            # Get lines
            lines = {}
            for r in candidates:
                line = get_number_tuple(r["version"])[0]
                if line not in lines:
                    lines[line] = []
                lines[line].append(r)
            
            # Choose line
            if current is not None:
                chosen_line = min(lines.keys())
            else:
                chosen_line = max(lines.keys())
            
            # Choose best in line
            line_releases = lines[chosen_line]
            line_releases.sort(key=lambda r: (version_key(r["version"]), r["build"]), reverse=True)
            pick = {"version": line_releases[0]["version"], "build": line_releases[0]["build"]}
    
    return {
        "offered": [{"version": r["version"], "build": r["build"]} for r in offered_sorted_final],
        "pick": pick
    }
