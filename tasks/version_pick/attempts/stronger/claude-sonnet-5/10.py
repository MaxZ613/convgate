import re
from datetime import date

STAGE_ORDER = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}

def parse_version(s):
    m = re.match(r'^(\d+(?:\.\d+){0,3})(?:-([a-z]+)(\d*))?$', s)
    nums = m.group(1).split('.')
    parts = [int(x) for x in nums]
    while len(parts) < 4:
        parts.append(0)
    stage = m.group(2)
    counter_str = m.group(3)
    if stage is None:
        counter = 1
        stage_key = None
    else:
        counter = int(counter_str) if counter_str else 1
        stage_key = stage
    return (parts, stage_key, counter)

def version_key(parsed):
    parts, stage, counter = parsed
    return (parts, STAGE_ORDER[stage], counter)

def is_unfinished(parsed):
    return parsed[1] in ('preview', 'beta', 'rc')

def versions_equal(v1, v2):
    return version_key(v1) == version_key(v2)

def version_lower(v1, v2):
    return version_key(v1) < version_key(v2)

def meets_limit(rel_parsed, limit):
    kind = limit['kind']
    v_parsed = parse_version(limit['version'])
    if kind == 'from':
        return not version_lower(rel_parsed, v_parsed)
    elif kind == 'below':
        if version_lower(rel_parsed, v_parsed):
            return True
        if versions_equal(rel_parsed, v_parsed):
            return False
        # rel >= v_parsed in full ordering, but check "below" semantics
        # below: release < V. If V has no stage, unfinished versions with same number as V don't meet limit
        if v_parsed[1] is None:
            if rel_parsed[0] == v_parsed[0] and is_unfinished(rel_parsed):
                return False
        return False
    elif kind == 'upto':
        # count written parts in limit version string
        num_str = limit['version'].split('-')[0]
        n_parts = len(num_str.split('.'))
        rel_cut = rel_parsed[0][:n_parts]
        v_cut = v_parsed[0][:n_parts]
        # compare as whole numbers part by part
        return rel_cut <= v_cut
    elif kind == 'not':
        return not versions_equal(rel_parsed, v_parsed)
    return True

def solve(data):
    releases = data['releases']
    limits = data['limits']
    current = data['current']
    today = date.fromisoformat(data['today'])
    wait = data['wait']
    
    current_parsed = parse_version(current) if current else None
    
    # precompute unfinished-from limits
    unfinished_from_numbers = set()
    for lim in limits:
        if lim['kind'] == 'from':
            vp = parse_version(lim['version'])
            if is_unfinished(vp):
                unfinished_from_numbers.add(tuple(vp[0]))
    
    offered = []
    
    for rel in releases:
        vstr = rel['version']
        rp = parse_version(vstr)
        
        # check all limits
        ok = True
        for lim in limits:
            if not meets_limit(rp, lim):
                ok = False
                break
        if not ok:
            continue
        
        # unfinished rule
        if is_unfinished(rp):
            if tuple(rp[0]) not in unfinished_from_numbers:
                continue
        
        # withdrawn rule
        if rel['withdrawn']:
            if current_parsed is None or not versions_equal(rp, current_parsed):
                continue
        
        # wait rule
        if rp[1] != 'fix':
            released_date = date.fromisoformat(rel['released'])
            days_passed = (today - released_date).days
            if days_passed <= wait:
                continue
        
        offered.append(rel)
    
    # sort offered: highest version first, equal versions by build lowest first
    def offered_sort_key(rel):
        rp = parse_version(rel['version'])
        return (version_key(rp), rel['build'])
    
    # we want highest version first, but equal versions lowest build first
    # so sort by (-version_key doesn't work directly since version_key has tuples)
    # instead sort ascending by version then build, then reverse groups but keep build order within group
    
    # Approach: sort by version descending, but for same version, build ascending
    def sort_key(rel):
        rp = parse_version(rel['version'])
        vk = version_key(rp)
        return vk
    
    # Group by version equality, then order groups by version descending, and within group by build ascending
    # Simple approach: sort by (negative-ish version, build) - but version_key isn't numeric negatable easily
    # Use a custom sort: first sort by build ascending (stable), then sort by version descending (stable sort preserves build order within same version)
    
    offered_sorted = sorted(offered, key=lambda r: r['build'])
    offered_sorted = sorted(offered_sorted, key=lambda r: version_key(parse_version(r['version'])), reverse=True)
    
    offered_output = [{"version": r['version'], "build": r['build']} for r in offered_sorted]
    
    # Now determine pick
    # candidates: releases on offer whose version is not lower than current
    candidates = []
    for rel in offered:
        rp = parse_version(rel['version'])
        if current_parsed is None:
            candidates.append(rel)
        else:
            if not version_lower(rp, current_parsed):
                candidates.append(rel)
    
    pick = None
    if candidates:
        # group by line (first part of number)
        lines = {}
        for rel in candidates:
            rp = parse_version(rel['version'])
            line = rp[0][0]
            lines.setdefault(line, []).append(rel)
        
        if current is not None:
            chosen_line = min(lines.keys())
        else:
            chosen_line = max(lines.keys())
        
        line_releases = lines[chosen_line]
        
        # pick highest version, then highest build
        def pick_key(rel):
            rp = parse_version(rel['version'])
            return (version_key(rp), rel['build'])
        
        best = max(line_releases, key=pick_key)
        pick = {"version": best['version'], "build": best['build']}
    
    return {"offered": offered_output, "pick": pick}
