import json
from datetime import date, timedelta
import re

def parse_version(v_str):
    """Parse version string into (number_parts, stage, counter)"""
    # Split on '-' for stage
    if '-' in v_str:
        num_part, stage_part = v_str.split('-', 1)
    else:
        num_part, stage_part = v_str, None
    
    # Parse number parts
    parts = [int(x) for x in num_part.split('.')]
    # Pad to 4 parts
    while len(parts) < 4:
        parts.append(0)
    
    # Parse stage
    if stage_part is None:
        stage = 'release'
        counter = 0
    else:
        m = re.match(r'^(preview|beta|rc|fix)(\d+)?$', stage_part)
        stage = m.group(1)
        counter = int(m.group(2)) if m.group(2) else 1
    
    return (parts, stage, counter)

def stage_order(stage):
    order = {'preview': 0, 'beta': 1, 'rc': 2, 'release': 3, 'fix': 4}
    return order[stage]

def version_key(v_str):
    parts, stage, counter = parse_version(v_str)
    return (parts, stage_order(stage), counter)

def compare_versions(a_str, b_str):
    """Return -1, 0, 1"""
    ak = version_key(a_str)
    bk = version_key(b_str)
    if ak < bk: return -1
    if ak > bk: return 1
    return 0

def is_unfinished(v_str):
    _, stage, _ = parse_version(v_str)
    return stage in ('preview', 'beta', 'rc')

def versions_equal(a, b):
    return compare_versions(a, b) == 0

def check_below_limit(release_v, limit_v):
    """below: release < limit_v. If limit_v has no stage, unfinished with same number don't meet limit."""
    lparts, lstage, lcounter = parse_version(limit_v)
    rparts, rstage, rcounter = parse_version(release_v)
    
    cmp = compare_versions(release_v, limit_v)
    if cmp >= 0:
        return False
    # release < limit_v, but check extra rule
    if lstage == 'release':  # limit has no stage
        if rparts == lparts and rstage in ('preview', 'beta', 'rc'):
            return False  # unfinished with same number don't meet limit
    return True

def check_upto_limit(release_v, limit_v):
    """upto: release's number cut to as many parts as written in limit_v is <= limit_v"""
    # limit_v never has a stage
    limit_str_parts = limit_v.split('.')
    n = len(limit_str_parts)
    limit_num = [int(x) for x in limit_str_parts]
    
    rparts, _, _ = parse_version(release_v)
    release_cut = rparts[:n]
    
    return release_cut <= limit_num

def meets_limits(release_v, limits):
    for limit in limits:
        kind = limit['kind']
        lv = limit['version']
        if kind == 'from':
            if compare_versions(release_v, lv) < 0:
                return False
        elif kind == 'below':
            if not check_below_limit(release_v, lv):
                return False
        elif kind == 'upto':
            if not check_upto_limit(release_v, lv):
                return False
        elif kind == 'not':
            if versions_equal(release_v, lv):
                return False
    return True

def solve(data):
    releases = data['releases']
    limits = data['limits']
    current = data['current']
    today_str = data['today']
    wait = data['wait']
    
    today = date.fromisoformat(today_str)
    
    # Find unfinished versions in 'from' limits
    from_unfinished_numbers = set()
    for limit in limits:
        if limit['kind'] == 'from':
            lv = limit['version']
            if is_unfinished(lv):
                parts, _, _ = parse_version(lv)
                from_unfinished_numbers.add(tuple(parts))
    
    offered = []
    for rel in releases:
        v = rel['version']
        b = rel['build']
        released = date.fromisoformat(rel['released'])
        withdrawn = rel['withdrawn']
        
        if not meets_limits(v, limits):
            continue
        
        rparts, rstage, rcounter = parse_version(v)
        
        # Unfinished check
        if is_unfinished(v):
            if tuple(rparts) not in from_unfinished_numbers:
                continue
        
        # Withdrawn check
        if withdrawn:
            if current is None or not versions_equal(v, current):
                continue
        
        # Wait check (fix stage skips wait)
        if rstage != 'fix':
            days_passed = (today - released).days
            if days_passed <= wait:
                continue
        
        offered.append(rel)
    
    # Sort offered: highest version first, equal versions by build lowest first
    def offered_sort_key(rel):
        return ([-x for x in version_key(rel['version'])[0]], -stage_order(version_key(rel['version'])[1]), -version_key(rel['version'])[2], rel['build'])
    
    offered_sorted = sorted(offered, key=lambda rel: (version_key(rel['version']), rel['build']))
    offered_sorted.reverse()
    # For equal versions, build lowest first - need stable sort handling
    # Sort: primary descending version, secondary ascending build
    offered_sorted = sorted(offered, key=lambda rel: ([-x for x in version_key(rel['version'])[0]], -stage_order(parse_version(rel['version'])[1]), -parse_version(rel['version'])[2], rel['build']))
    
    # Pick logic
    if current is not None:
        candidates = [r for r in offered if compare_versions(r['version'], current) >= 0]
    else:
        candidates = list(offered)
    
    pick = None
    if candidates:
        if current is not None:
            # lowest line that has a candidate
            lines = [parse_version(r['version'])[0][0] for r in candidates]
            target_line = min(lines)
        else:
            lines = [parse_version(r['version'])[0][0] for r in candidates]
            target_line = max(lines)
        
        line_candidates = [r for r in candidates if parse_version(r['version'])[0][0] == target_line]
        # Pick highest version, highest build among equals
        line_candidates.sort(key=lambda r: (version_key(r['version']), r['build']))
        pick = line_candidates[-1]
    
    result_offered = [{"version": r['version'], "build": r['build']} for r in offered_sorted]
    result_pick = {"version": pick['version'], "build": pick['build']} if pick else None
    
    return {"offered": result_offered, "pick": result_pick}
