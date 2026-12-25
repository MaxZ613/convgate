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
        parts = tuple(parts[:4])
        
        if stage_part is None:
            stage = None
            counter = 0
        else:
            stage_name = None
            counter = 1
            for s in ['preview', 'beta', 'rc', 'fix']:
                if stage_part.startswith(s):
                    stage_name = s
                    remainder = stage_part[len(s):]
                    if remainder:
                        counter = int(remainder)
                    break
            stage = stage_name
            counter = counter if stage else 0
        
        return (parts, stage, counter)
    
    def version_key(v):
        """Return comparable key for version"""
        parts, stage, counter = v
        stage_order = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}
        return (parts, stage_order.get(stage, 5), counter)
    
    def is_unfinished(v):
        """Check if version is unfinished"""
        _, stage, _ = v
        return stage in ['preview', 'beta', 'rc']
    
    def versions_equal(v1, v2):
        """Check if two versions are equal"""
        return version_key(v1) == version_key(v2)
    
    def version_lower(v1, v2):
        """Check if v1 < v2"""
        return version_key(v1) < version_key(v2)
    
    def meets_limit(release_version, limit):
        """Check if release version meets a limit"""
        kind = limit["kind"]
        limit_v = parse_version(limit["version"])
        
        if kind == "from":
            return not version_lower(release_version, limit_v)
        elif kind == "below":
            limit_parts, limit_stage, _ = limit_v
            if limit_stage is None:
                # Unfinished versions with same number don't meet
                rel_parts, rel_stage, _ = release_version
                if rel_parts == limit_parts and is_unfinished(release_version):
                    return False
            return version_lower(release_version, limit_v)
        elif kind == "upto":
            limit_parts, _, _ = limit_v
            rel_parts, _, _ = release_version
            # Count non-zero parts in limit
            count = 0
            for p in limit_parts:
                if count == 0 and p == 0:
                    continue
                count += 1
                if count > 4:
                    break
            count = max(1, min(4, len([p for p in limit_parts if p != 0 or limit_parts[:limit_parts.index(p)+1].count(0) == 0])))
            # Actually, count non-zero trailing parts properly
            for i in range(3, -1, -1):
                if limit_parts[i] != 0:
                    count = i + 1
                    break
            else:
                count = 1
            count = limit["version"].count(".") + 1
            rel_cmp = rel_parts[:count]
            limit_cmp = limit_parts[:count]
            return rel_cmp <= limit_cmp
        elif kind == "not":
            return not versions_equal(release_version, limit_v)
        return True
    
    def is_on_offer(rel):
        """Check if release is on offer"""
        rel_version = parse_version(rel["version"])
        
        # Check all limits
        for limit in limits:
            if not meets_limit(rel_version, limit):
                return False
        
        # Unfinished rule
        if is_unfinished(rel_version):
            has_matching_from = False
            for limit in limits:
                if limit["kind"] == "from":
                    limit_v = parse_version(limit["version"])
                    if limit_v[0] == rel_version[0] and is_unfinished(limit_v):
                        has_matching_from = True
                        break
            if not has_matching_from:
                return False
        
        # Withdrawn rule
        if rel["withdrawn"]:
            if current is None or not versions_equal(rel_version, parse_version(current)):
                return False
        
        # Wait rule
        if rel_version[1] != 'fix':  # Not a fix release
            released = datetime.strptime(rel["released"], "%Y-%m-%d")
            days_passed = (today - released).days
            if days_passed <= wait:
                return False
        
        return True
    
    offered = [r for r in releases if is_on_offer(r)]
    offered.sort(key=lambda r: (version_key(parse_version(r["version"])), r["build"]), reverse=True)
    
    # Filter for pick
    pick_candidates = []
    if current is None:
        pick_candidates = offered
    else:
        current_v = parse_version(current)
        pick_candidates = [r for r in offered if not version_lower(parse_version(r["version"]), current_v)]
    
    pick = None
    if pick_candidates:
        if current is None:
            # Highest line
            highest_line = max(parse_version(r["version"])[0][0] for r in pick_candidates)
            line_candidates = [r for r in pick_candidates if parse_version(r["version"])[0][0] == highest_line]
        else:
            # Lowest line >= current
            current_v = parse_version(current)
            current_line = current_v[0][0]
            valid_lines = [parse_version(r["version"])[0][0] for r in pick_candidates]
            valid_lines = [l for l in valid_lines if l >= current_line]
            if valid_lines:
                lowest_line = min(valid_lines)
                line_candidates = [r for r in pick_candidates if parse_version(r["version"])[0][0] == lowest_line]
            else:
                line_candidates = []
        
        if line_candidates:
            line_candidates.sort(key=lambda r: (version_key(parse_version(r["version"])), r["build"]), reverse=True)
            pick = {"version": line_candidates[0]["version"], "build": line_candidates[0]["build"]}
    
    return {
        "offered": [{"version": r["version"], "build": r["build"]} for r in offered],
        "pick": pick
    }
