import re
from datetime import date

STAGE_ORDER = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}

def parse_version(v):
    m = re.match(r'^(\d+(?:\.\d+){0,3})(?:-([a-z]+)(\d+)?)?$', v)
    nums = m.group(1)
    parts = [int(x) for x in nums.split('.')]
    while len(parts) < 4:
        parts.append(0)
    stage = m.group(2)
    counter = m.group(3)
    if stage is None:
        counter_val = 1
    else:
        counter_val = int(counter) if counter else 1
    return (parts, stage, counter_val)

def version_key(pv):
    parts, stage, counter = pv
    return (parts, STAGE_ORDER[stage], counter)

def is_unfinished(pv):
    return pv[1] in ('preview', 'beta', 'rc')

def versions_equal(pv1, pv2):
    return version_key(pv1) == version_key(pv2)

def version_lt(pv1, pv2):
    return version_key(pv1) < version_key(pv2)

def meets_limit(rel_pv, limit):
    kind = limit['kind']
    v_pv = parse_version(limit['version'])
    if kind == 'from':
        return not version_lt(rel_pv, v_pv)
    elif kind == 'below':
        if version_lt(rel_pv, v_pv):
            return True
        if versions_equal(rel_pv, v_pv):
            return False
        # rel_pv >= v_pv and not equal -> rel higher, not below
        # check special case: v has no stage, unfinished with same number as V
        if v_pv[1] is None and is_unfinished(rel_pv) and rel_pv[0] == v_pv[0]:
            return False
        return False
    elif kind == 'upto':
        # count parts written in V
        # need original string to know how many parts written
        s = limit['version']
        num_part = s.split('-')[0]
        n_parts = len(num_part.split('.'))
        rel_cut = rel_pv[0][:n_parts]
        v_cut = v_pv[0][:n_parts]
        return rel_cut <= v_cut
    elif kind == 'not':
        return not versions_equal(rel_pv, v_pv)
    return True

def solve(data):
    releases = data['releases']
    limits = data['limits']
    current = data['current']
    today = date.fromisoformat(data['today'])
    wait = data['wait']
    
    current_pv = parse_version(current) if current else None
    
    # parse all releases
    parsed = []
    for r in releases:
        pv = parse_version(r['version'])
        parsed.append((r, pv))
    
    # find unfinished froms numbers for exemption rule
    from_unfinished_numbers = set()
    for lim in limits:
        if lim['kind'] == 'from':
            v_pv = parse_version(lim['version'])
            if is_unfinished(v_pv):
                from_unfinished_numbers.add(tuple(v_pv[0]))
    
    offered = []
    for r, pv in parsed:
        # check limits
        ok = True
        for lim in limits:
            if not meets_limit(pv, lim):
                ok = False
                break
        if not ok:
            continue
        
        # unfinished rule
        if is_unfinished(pv):
            if tuple(pv[0]) not in from_unfinished_numbers:
                continue
        
        # withdrawn rule
        if r['withdrawn']:
            if current_pv is None or not versions_equal(pv, current_pv):
                continue
        
        # wait rule
        if pv[1] != 'fix':
            released = date.fromisoformat(r['released'])
            days_passed = (today - released).days
            if not (days_passed > wait):
                continue
        
        offered.append((r, pv))
    
    # sort offered: highest version first, equal versions by build lowest first
    def sort_key(item):
        r, pv = item
        return (version_key(pv), r['build'])
    
    offered_sorted_desc = sorted(offered, key=lambda item: (version_key(item[1]),), reverse=True)
    # need to handle equal versions tie by build ascending, but overall version descending
    # group by version_key
    offered_sorted_desc = sorted(offered, key=lambda item: version_key(item[1]), reverse=True)
    
    # now within same version group, need build ascending, but current sort already stable - 
    # let's do manual: sort primarily by version desc, secondarily by build asc
    offered_final = sorted(offered, key=lambda item: (version_key(item[1]), item[0]['build']))
    # group consecutive same version_key together already ascending; now reverse groups but keep build asc within group
    from itertools import groupby
    groups = []
    for k, g in groupby(offered_final, key=lambda item: version_key(item[1])):
        groups.append((k, list(g)))
    groups.sort(key=lambda x: x[0], reverse=True)
    offered_result = []
    for k, g in groups:
        offered_result.extend(g)
    
    offered_json = [{"version": r['version'], "build": r['build']} for r, pv in offered_result]
    
    # pick
    participating = []
    for r, pv in offered:
        if current_pv is None or not version_lt(pv, current_pv):
            participating.append((r, pv))
    
    pick = None
    if participating:
        if current_pv is not None:
            # lowest line that has a release participating
            lines = set(pv[0][0] for r, pv in participating)
            target_line = min(lines)
        else:
            lines = set(pv[0][0] for r, pv in participating)
            target_line = max(lines)
        
        candidates = [(r, pv) for r, pv in participating if pv[0][0] == target_line]
        # highest version, then highest build
        best = max(candidates, key=lambda item: (version_key(item[1]), item[0]['build']))
        pick = {"version": best[0]['version'], "build": best[0]['build']}
    
    return {"offered": offered_json, "pick": pick}
