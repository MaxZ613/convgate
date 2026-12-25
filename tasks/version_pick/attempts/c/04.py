import json
from datetime import datetime

def solve(data):
    releases = data["releases"]
    limits = data["limits"]
    current = data["current"]
    today = datetime.strptime(data["today"], "%Y-%m-%d").date()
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
        
        if stage_part:
            stage_name = None
            counter = 1
            for s in ['preview', 'beta', 'rc', 'fix']:
                if stage_part.startswith(s):
                    stage_name = s
                    rest = stage_part[len(s):]
                    if rest:
                        counter = int(rest)
                    break
            if stage_name is None:
                raise ValueError(f"Unknown stage in {v}")
            stage = (s, counter)
        else:
            stage = ('', 1)
        
        return (parts, stage)
    
    def version_sort_key(v):
        parts, (stage_name, counter) = v
        stage_order = {'preview': 0, 'beta': 1, 'rc': 2, '': 3, 'fix': 4}
        return (parts, stage_order[stage_name], counter)
    
    def is_unfinished(v):
        _, (stage_name, _) = v
        return stage_name in ['preview', 'beta', 'rc']
    
    def versions_equal(v1, v2):
        return not (version_sort_key(v1) < version_sort_key(v2)) and not (version_sort_key(v2) < version_sort_key(v1))
    
    def check_limit(rel_version, limit):
        limit_kind = limit["kind"]
        limit_v = parse_version(limit["version"])
        
        if limit_kind == "from":
            return not (version_sort_key(rel_version) < version_sort_key(limit_v))
        elif limit_kind == "below":
            limit_parts = limit_v[0]
            limit_stage = limit_v[1]
            if limit_stage[0] == '':
                if rel_version[0] == limit_parts and is_unfinished(rel_version):
                    return False
            return version_sort_key(rel_version) < version_sort_key(limit_v)
        elif limit_kind == "upto":
            limit_parts = limit_v[0]
            limit_str = limit["version"]
            num_parts = len(limit_str.split('.'))
            rel_truncated = rel_version[0][:num_parts]
            limit_truncated = limit_parts[:num_parts]
            return rel_truncated <= limit_truncated
        elif limit_kind == "not":
            return not versions_equal(rel_version, limit_v)
        return True
    
    parsed_current = parse_version(current) if current else None
    
    offered = []
    
    for release in releases:
        rel_version = parse_version(release["version"])
        
        for limit in limits:
            if not check_limit(rel_version, limit):
                break
        else:
            unfinished = is_unfinished(rel_version)
            if unfinished:
                has_matching_from_unfinished = False
                for limit in limits:
                    if limit["kind"] == "from":
                        limit_v = parse_version(limit["version"])
                        if limit_v[0] == rel_version[0] and is_unfinished(limit_v):
                            has_matching_from_unfinished = True
                            break
                if not has_matching_from_unfinished:
                    continue
            
            if release["withdrawn"] and (parsed_current is None or not versions_equal(rel_version, parsed_current)):
                continue
            
            released = datetime.strptime(release["released"], "%Y-%m-%d").date()
            days_passed = (today - released).days
            if rel_version[1][0] != 'fix' and days_passed <= wait:
                continue
            
            offered.append((rel_version, release))
    
    offered.sort(key=lambda x: (version_sort_key(x[0]), x[1]["build"]), reverse=True)
    
    pick = None
    if offered:
        eligible = [(v, r) for v, r in offered if parsed_current is None or not (version_sort_key(v) < version_sort_key(parsed_current))]
        
        if eligible:
            if parsed_current is None:
                lowest_line = max(v[0][0] for v, _ in eligible)
            else:
                lowest_line = min(v[0][0] for v, _ in eligible)
            
            same_line = [(v, r) for v, r in eligible if v[0][0] == lowest_line]
            same_line.sort(key=lambda x: (version_sort_key(x[0]), x[1]["build"]), reverse=True)
            
            best_v, best_r = same_line[0]
            pick = {"version": best_r["version"], "build": best_r["build"]}
    
    offered_output = []
    for v, r in offered:
        offered_output.append({"version": r["version"], "build": r["build"]})
    
    return {
        "offered": offered_output,
        "pick": pick
    }
