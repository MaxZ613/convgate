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
        
        return (tuple(parts), stage, counter)
    
    def stage_order(stage, counter):
        """Return stage ordering value"""
        order = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}
        return (order[stage], counter)
    
    def compare_versions(v1, v2):
        """Return -1 if v1 < v2, 0 if equal, 1 if v1 > v2"""
        num1, stage1, counter1 = parse_version(v1)
        num2, stage2, counter2 = parse_version(v2)
        
        if num1 < num2:
            return -1
        elif num1 > num2:
            return 1
        
        order1 = stage_order(stage1, counter1)
        order2 = stage_order(stage2, counter2)
        
        if order1 < order2:
            return -1
        elif order1 > order2:
            return 1
        return 0
    
    def versions_equal(v1, v2):
        return compare_versions(v1, v2) == 0
    
    def is_unfinished(v):
        _, stage, _ = parse_version(v)
        return stage in ['preview', 'beta', 'rc']
    
    def get_number(v):
        num, _, _ = parse_version(v)
        return num
    
    def meets_limit(version, limit):
        kind = limit["kind"]
        limit_v = limit["version"]
        
        if kind == "from":
            return compare_versions(version, limit_v) >= 0
        elif kind == "below":
            cmp = compare_versions(version, limit_v)
            if cmp >= 0:
                return False
            limit_num, limit_stage, _ = parse_version(limit_v)
            if limit_stage is None:
                ver_num, ver_stage, _ = parse_version(version)
                if ver_num == limit_num and is_unfinished(version):
                    return False
            return True
        elif kind == "upto":
            limit_num, _, _ = parse_version(limit_v)
            ver_num, _, _ = parse_version(version)
            limit_parts = limit_num.count(limit_num[-1]) if limit_num else 0
            limit_v_parts = len(limit_v.split('.'))
            ver_trimmed = ver_num[:limit_v_parts]
            limit_trimmed = limit_num[:limit_v_parts]
            return ver_trimmed <= limit_trimmed
        elif kind == "not":
            return not versions_equal(version, limit_v)
        return True
    
    def is_on_offer(release):
        version = release["version"]
        
        for limit in limits:
            if not meets_limit(version, limit):
                return False
        
        if is_unfinished(version):
            has_unfinished_from = False
            ver_num = get_number(version)
            for limit in limits:
                if limit["kind"] == "from":
                    if is_unfinished(limit["version"]) and get_number(limit["version"]) == ver_num:
                        has_unfinished_from = True
                        break
            if not has_unfinished_from:
                return False
        
        if release["withdrawn"] and not (current and versions_equal(version, current)):
            return False
        
        released = datetime.strptime(release["released"], "%Y-%m-%d").date()
        days_passed = (today - released).days
        _, stage, _ = parse_version(version)
        if stage != 'fix' and days_passed <= wait:
            return False
        
        return True
    
    offered = [r for r in releases if is_on_offer(r)]
    def in_order(v):
        return get_number(v), stage_order(*parse_version(v)[1:])
    
    offered.sort(key=lambda r: (in_order(r["version"]), r["build"]), reverse=True)
    
    offered_output = [{"version": r["version"], "build": r["build"]} for r in offered]
    
    if current is None:
        candidates = offered
    else:
        candidates = [r for r in offered if compare_versions(r["version"], current) >= 0]
    
    pick = None
    if candidates:
        lines = {}
        for r in candidates:
            line = get_number(r["version"])[0]
            if line not in lines:
                lines[line] = []
            lines[line].append(r)
        
        if current is None:
            chosen_line = max(lines.keys())
        else:
            chosen_line = min(lines.keys())
        
        line_candidates = lines[chosen_line]
        line_candidates.sort(key=lambda r: (in_order(r["version"]), r["build"]), reverse=True)
        pick = {"version": line_candidates[0]["version"], "build": line_candidates[0]["build"]}
    
    return {"offered": offered_output, "pick": pick}
