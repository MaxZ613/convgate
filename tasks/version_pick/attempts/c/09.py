import json
from datetime import datetime, timedelta

def solve(data):
    releases = data["releases"]
    limits = data["limits"]
    current = data["current"]
    today = datetime.strptime(data["today"], "%Y-%m-%d").date()
    wait = data["wait"]
    
    def parse_version(v_str):
        """Parse version string into (number_parts, stage, counter)"""
        if '-' in v_str:
            num_part, stage_part = v_str.rsplit('-', 1)
        else:
            num_part = v_str
            stage_part = None
        
        # Parse number parts
        num_parts = tuple(int(x) for x in num_part.split('.'))
        # Pad to 4 parts
        num_parts = num_parts + (0,) * (4 - len(num_parts))
        
        # Parse stage
        stage_order = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}
        stage = None
        counter = 1
        
        if stage_part:
            for s in ['preview', 'beta', 'rc', 'fix']:
                if stage_part.startswith(s):
                    stage = s
                    rest = stage_part[len(s):]
                    if rest:
                        counter = int(rest)
                    break
        
        return (num_parts, stage, counter)
    
    def version_key(v_str):
        """Return comparable key for version"""
        num_parts, stage, counter = parse_version(v_str)
        stage_val = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}[stage]
        return (num_parts, stage_val, counter)
    
    def versions_equal(v1, v2):
        """Check if two versions are equal"""
        return version_key(v1) == version_key(v2)
    
    def version_cmp(v1, v2):
        """Compare two versions. Returns -1, 0, or 1"""
        k1, k2 = version_key(v1), version_key(v2)
        if k1 < k2:
            return -1
        elif k1 > k2:
            return 1
        return 0
    
    def is_unfinished(v_str):
        """Check if version is unfinished"""
        _, stage, _ = parse_version(v_str)
        return stage in ['preview', 'beta', 'rc']
    
    def meets_limit(rel_version, limit):
        """Check if release meets a limit"""
        kind = limit["kind"]
        limit_version = limit["version"]
        
        if kind == "from":
            return version_cmp(rel_version, limit_version) >= 0
        elif kind == "below":
            cmp = version_cmp(rel_version, limit_version)
            if cmp >= 0:
                return False
            # If limit_version has no stage and same number, unfinished ruled out
            limit_num, limit_stage, _ = parse_version(limit_version)
            if limit_stage is None:
                rel_num, rel_stage, _ = parse_version(rel_version)
                if rel_num == limit_num and rel_stage in ['preview', 'beta', 'rc']:
                    return False
            return True
        elif kind == "upto":
            limit_num, _, _ = parse_version(limit_version)
            rel_num, _, _ = parse_version(rel_version)
            # Find how many parts in limit_version
            parts_count = len(limit_version.split('.'))
            limit_cmp = limit_num[:parts_count]
            rel_cmp = rel_num[:parts_count]
            return rel_cmp <= limit_cmp
        elif kind == "not":
            return not versions_equal(rel_version, limit_version)
        return True
    
    # Filter releases on offer
    offered = []
    for rel in releases:
        version = rel["version"]
        build = rel["build"]
        released = datetime.strptime(rel["released"], "%Y-%m-%d").date()
        withdrawn = rel["withdrawn"]
        
        # Check all limits
        if not all(meets_limit(version, limit) for limit in limits):
            continue
        
        # Rule out unfinished unless from limit has same number unfinished
        if is_unfinished(version):
            rel_num, _, _ = parse_version(version)
            has_from_unfinished = False
            for limit in limits:
                if limit["kind"] == "from":
                    limit_num, limit_stage, _ = parse_version(limit["version"])
                    if limit_num == rel_num and limit_stage in ['preview', 'beta', 'rc']:
                        has_from_unfinished = True
                        break
            if not has_from_unfinished:
                continue
        
        # Rule out withdrawn unless equal to current
        if withdrawn and (current is None or not versions_equal(version, current)):
            continue
        
        # Rule out if wait not met (except fix stage)
        _, stage, _ = parse_version(version)
        if stage != 'fix':
            days_passed = (today - released).days
            if days_passed <= wait:
                continue
        
        offered.append((version, build))
    
    # Sort offered highest version first, then highest build
    offered.sort(key=lambda x: (version_key(x[0]), x[1]), reverse=True)
    
    # Find pick
    pick = None
    if offered:
        # Filter to versions >= current
        candidates = []
        for version, build in offered:
            if current is None or version_cmp(version, current) >= 0:
                candidates.append((version, build))
        
        if candidates:
            if current is None:
                # Highest line
                max_line = max(parse_version(v)[0][0] for v, _ in candidates)
                candidates = [(v, b) for v, b in candidates if parse_version(v)[0][0] == max_line]
            else:
                # Lowest line
                min_line = min(parse_version(v)[0][0] for v, _ in candidates)
                candidates = [(v, b) for v, b in candidates if parse_version(v)[0][0] == min_line]
            
            # Highest version, highest build
            candidates.sort(key=lambda x: (version_key(x[0]), x[1]), reverse=True)
            pick = {"version": candidates[0][0], "build": candidates[0][1]}
    
    return {
        "offered": [{"version": v, "build": b} for v, b in offered],
        "pick": pick
    }
