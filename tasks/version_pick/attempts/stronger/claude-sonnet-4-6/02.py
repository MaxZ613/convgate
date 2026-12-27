import json
from datetime import date, timedelta
import re

def parse_version(v_str):
    """Parse a version string into (number_parts, stage, counter)"""
    # Split on '-' to get number and optional stage
    if '-' in v_str:
        num_str, stage_str = v_str.split('-', 1)
    else:
        num_str = v_str
        stage_str = None
    
    # Parse number parts
    parts = [int(x) for x in num_str.split('.')]
    # Pad to 4 parts
    while len(parts) < 4:
        parts.append(0)
    
    # Parse stage
    if stage_str is None:
        stage = 'release'
        counter = 0
    else:
        # Find stage name and optional counter
        m = re.match(r'^(preview|beta|rc|fix)(\d+)?$', stage_str)
        stage = m.group(1)
        if m.group(2) is not None:
            counter = int(m.group(2))
        else:
            counter = 1
    
    # Stage order: preview=0, beta=1, rc=2, release=3, fix=4
    stage_order = {'preview': 0, 'beta': 1, 'rc': 2, 'release': 3, 'fix': 4}
    
    return (parts, stage_order[stage], counter, stage)

def version_key(v_str):
    parts, stage_order, counter, stage = parse_version(v_str)
    return (parts, stage_order, counter)

def versions_equal(a, b):
    return version_key(a) == version_key(b)

def version_lower(a, b):
    return version_key(a) < version_key(b)

def is_unfinished(v_str):
    _, _, _, stage = parse_version(v_str)
    return stage in ('preview', 'beta', 'rc')

def meets_limits(rel_version, limits):
    for lim in limits:
        kind = lim['kind']
        lv = lim['version']
        if kind == 'from':
            if version_lower(rel_version, lv):
                return False
        elif kind == 'below':
            lv_parsed = parse_version(lv)
            rv_parsed = parse_version(rel_version)
            # If V has no stage, unfinished with same number don't meet limit
            if lv_parsed[1] == 3 and lv_parsed[2] == 0:  # 'release' stage means no stage
                # Check if same number
                if rv_parsed[0] == lv_parsed[0] and is_unfinished(rel_version):
                    return False
            if not version_lower(rel_version, lv):
                return False
        elif kind == 'upto':
            # Count written parts in lv
            if '-' in lv:
                num_str, _ = lv.split('-', 1)
            else:
                num_str = lv
            lv_parts_written = num_str.split('.')
            n = len(lv_parts_written)
            lv_full = parse_version(lv)
            rv_full = parse_version(rel_version)
            # Cut release version to n parts
            rv_cut = rv_full[0][:n]
            lv_cut = lv_full[0][:n]
            if rv_cut > lv_cut:
                return False
        elif kind == 'not':
            if versions_equal(rel_version, lv):
                return False
    return True

def solve(data):
    releases = data['releases']
    limits = data['limits']
    current = data['current']
    today_str = data['today']
    wait = data['wait']
    
    today = date.fromisoformat(today_str)
    
    # Determine which releases are on offer
    offered = []
    for rel in releases:
        rv = rel['version']
        
        # Check limits
        if not meets_limits(rv, limits):
            continue
        
        # Unfinished check
        if is_unfinished(rv):
            # Allowed only if a 'from' limit has unfinished version with same number
            rv_parts = parse_version(rv)[0]
            allowed = False
            for lim in limits:
                if lim['kind'] == 'from':
                    lv = lim['version']
                    if is_unfinished(lv):
                        lv_parts = parse_version(lv)[0]
                        if lv_parts == rv_parts:
                            allowed = True
                            break
            if not allowed:
                continue
        
        # Withdrawn check
        if rel['withdrawn']:
            if current is None or not versions_equal(rv, current):
                continue
        
        # Wait check
        _, _, _, stage = parse_version(rv)
        if stage != 'fix':
            rel_date = date.fromisoformat(rel['released'])
            days_passed = (today - rel_date).days
            if days_passed <= wait:
                continue
        
        offered.append({'version': rv, 'build': rel['build']})
    
    # Sort offered: highest version first, equal versions by build lowest first
    def offered_sort_key(r):
        return ([-x for x in version_key(r['version'])[0]], -version_key(r['version'])[1], -version_key(r['version'])[2], r['build'])
    
    offered.sort(key=offered_sort_key)
    
    # Pick
    # Among offered whose version >= current
    if current is None:
        candidates = offered[:]
    else:
        candidates = [r for r in offered if not version_lower(r['version'], current)]
    
    pick = None
    if candidates:
        if current is None:
            # Pick from highest line
            lines = [parse_version(r['version'])[0][0] for r in candidates]
            target_line = max(lines)
        else:
            lines = [parse_version(r['version'])[0][0] for r in candidates]
            target_line = min(lines)
        
        line_candidates = [r for r in candidates if parse_version(r['version'])[0][0] == target_line]
        
        # Pick highest version, then highest build
        def pick_key(r):
            k = version_key(r['version'])
            return (k, r['build'])
        
        pick = max(line_candidates, key=pick_key)
    
    return {'offered': offered, 'pick': pick}
