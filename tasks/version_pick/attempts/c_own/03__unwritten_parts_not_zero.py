from datetime import datetime
from dataclasses import dataclass
from typing import Optional
import json

def solve(data):
    releases = data["releases"]
    limits = data["limits"]
    current = data["current"]
    today = datetime.strptime(data["today"], "%Y-%m-%d").date()
    wait = data["wait"]
    
    # Parse version into comparable form
    def parse_version(v: str) -> tuple:
        # Returns (number_parts, stage, stage_counter, original_string)
        if '-' in v:
            num_part, stage_part = v.split('-', 1)
        else:
            num_part = v
            stage_part = None
        
        # Parse number parts
        num_parts = tuple(int(x) for x in num_part.split('.'))
        # Pad to 4 parts
        num_parts = num_parts + (0,) * (4 - len(num_parts))
        
        # Parse stage
        stage_order = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}
        stage = None
        stage_counter = 1
        
        if stage_part:
            for s in ['preview', 'beta', 'rc', 'fix']:
                if stage_part.startswith(s):
                    stage = s
                    counter_str = stage_part[len(s):]
                    if counter_str:
                        stage_counter = int(counter_str)
                    break
        
        return (num_parts, stage_order[stage], stage_counter, v)
    
    def version_equal(v1_parsed, v2_parsed) -> bool:
        return not (version_less(v1_parsed, v2_parsed) or version_less(v2_parsed, v1_parsed))
    
    def version_less(v1_parsed, v2_parsed) -> bool:
        # v1 < v2?
        num1, stage1, counter1, _ = v1_parsed
        num2, stage2, counter2, _ = v2_parsed
        
        if num1 != num2:
            return num1 < num2
        if stage1 != stage2:
            return stage1 < stage2
        return counter1 < counter2
    
    def version_le(v1_parsed, v2_parsed) -> bool:
        return version_less(v1_parsed, v2_parsed) or version_equal(v1_parsed, v2_parsed)
    
    def is_unfinished(v_parsed) -> bool:
        _, stage, _, _ = v_parsed
        return stage in [0, 1, 2]  # preview, beta, rc
    
    # Parse all versions
    parsed_releases = []
    for rel in releases:
        v_parsed = parse_version(rel["version"])
        parsed_releases.append((rel, v_parsed))
    
    current_parsed = parse_version(current) if current else None
    
    # Check limits
    def meets_limits(v_parsed, v_str) -> bool:
        for limit in limits:
            limit_v_parsed = parse_version(limit["version"])
            kind = limit["kind"]
            
            if kind == "from":
                if version_less(v_parsed, limit_v_parsed):
                    return False
            elif kind == "below":
                if not version_less(v_parsed, limit_v_parsed):
                    return False
                # If V has no stage and V has same number as release, unfinished versions don't meet
                if limit["version"].split('-')[0] == v_str.split('-')[0]:
                    if "-" not in limit["version"] and is_unfinished(v_parsed):
                        return False
            elif kind == "upto":
                # Compare only as many parts as in limit
                limit_num = tuple(int(x) for x in limit["version"].split('.'))
                rel_num = v_parsed[0][:len(limit_num)]
                if rel_num > limit_num:
                    return False
            elif kind == "not":
                if version_equal(v_parsed, limit_v_parsed):
                    return False
        
        return True
    
    # Filter on offer
    offered = []
    for rel, v_parsed in parsed_releases:
        v_str = rel["version"]
        
        # Check limits
        if not meets_limits(v_parsed, v_str):
            continue
        
        # Unfinished rule
        if is_unfinished(v_parsed):
            has_unfinished_from = any(
                is_unfinished(parse_version(lim["version"])) and
                parse_version(lim["version"])[0] == v_parsed[0]
                for lim in limits if lim["kind"] == "from"
            )
            if not has_unfinished_from:
                continue
        
        # Withdrawn rule
        if rel["withdrawn"]:
            if not (current_parsed and version_equal(v_parsed, current_parsed)):
                continue
        
        # Wait rule
        if rel["build"] != 999:  # Not a fix stage check - check stage directly
            _, stage, _, _ = v_parsed
            if stage != 4:  # Not 'fix'
                released = datetime.strptime(rel["released"], "%Y-%m-%d").date()
                days_passed = (today - released).days
                if days_passed <= wait:
                    continue
        
        offered.append((rel, v_parsed))
    
    # Sort offered
    offered.sort(key=lambda x: (x[1][0], x[1][1], x[1][2], -x[0]["build"]), reverse=True)
    
    # Pick
    pick = None
    if current_parsed is None:
        # Highest line
        if offered:
            highest_line = offered[0][1][0][0]
            candidates = [o for o in offered if o[1][0][0] == highest_line and not version_less(o[1], current_parsed or o[1])]
            if candidates:
                pick = max(candidates, key=lambda x: (x[1][:3], x[0]["build"]))
    else:
        # Lowest line with release >= current
        lines_with_candidates = {}
        for rel, v_parsed in offered:
            if not version_less(v_parsed, current_parsed):
                line = v_parsed[0][0]
                if line not in lines_with_candidates:
                    lines_with_candidates[line] = []
                lines_with_candidates[line].append((rel, v_parsed))
        
        if lines_with_candidates:
            lowest_line = min(lines_with_candidates.keys())
            candidates = lines_with_candidates[lowest_line]
            candidates.sort(key=lambda x: (x[1][0], x[1][1], x[1][2], x[0]["build"]), reverse=True)
            pick = candidates[0]
    
    result = {
        "offered": [{"version": o[0]["version"], "build": o[0]["build"]} for o in offered],
        "pick": {"version": pick[0]["version"], "build": pick[0]["build"]} if pick else None
    }
    
    return result
