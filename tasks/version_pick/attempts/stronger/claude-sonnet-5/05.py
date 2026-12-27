import re
from datetime import date

STAGE_ORDER = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}

def parse_version(s):
    m = re.match(r'^(\d+(?:\.\d+){0,3})(?:-([a-z]+)(\d*))?$', s)
    nums_str, stage, counter_str = m.groups()
    parts = [int(x) for x in nums_str.split('.')]
    while len(parts) < 4:
        parts.append(0)
    if stage is None:
        counter = 1
    else:
        counter = int(counter_str) if counter_str else 1
    return (parts, stage, counter)

def num_parts_written(s):
    m = re.match(r'^(\d+(?:\.\d+){0,3})', s)
    return len(m.group(1).split('.'))

def version_key(v):
    parts, stage, counter = v
    return (parts, STAGE_ORDER[stage], counter)

def is_equal(v1, v2):
    return version_key(v1) == version_key(v2)

def is_lower(v1, v2):
    return version_key(v1) < version_key(v2)

def is_unfinished(v):
    parts, stage, counter = v
    return stage in ('preview', 'beta', 'rc')

def meets_limit(rel_ver, rel_str, limit):
    kind = limit['kind']
    Vstr = limit['version']
    V = parse_version(Vstr)
    if kind == 'from':
        return not is_lower(rel_ver, V)
    elif kind == 'below':
        if is_lower(rel_ver, V):
            return True
        if is_equal(rel_ver, V):
            return False
        # rel_ver >= V in some sense but not lower and not equal means higher
        # check special case: V has no stage, unfinished versions with same number as V
        if V[1] is None:
            if rel_ver[0] == V[0] and is_unfinished(rel_ver):
                return False
        return False
    elif kind == 'upto':
        n = num_parts_written(Vstr)
        rel_parts = rel_ver[0][:n]
        v_parts = V[0][:n]
        return rel_parts <= v_parts
    elif kind == 'not':
        return not is_equal(rel_ver, V)
    return True

def solve(data):
    releases = data['releases']
    limits = data['limits']
    current_str = data['current']
    today_str = data['today']
    wait = data['wait']
    
    today = date.fromisoformat(today_str)
    current_ver = parse_version(current_str) if current_str else None
    
    from_limits_unfinished_numbers = set()
    for lim in limits:
        if lim['kind'] == 'from':
            V = parse_version(lim['version'])
            if is_unfinished(V):
                from_limits_unfinished_numbers.add(tuple(V[0]))
    
    parsed_releases = []
    for rel in releases:
        v = parse_version(rel['version'])
        parsed_releases.append((rel, v))
    
    offered = []
    
    for rel, v in parsed_releases:
        # check limits
        ok = True
        for lim in limits:
            if not meets_limit(v, rel['version'], lim):
                ok = False
                break
        if not ok:
            continue
        
        # unfinished rule
        if is_unfinished(v):
            if tuple(v[0]) not in from_limits_unfinished_numbers:
                continue
        
        # withdrawn rule
        if rel['withdrawn']:
            if current_ver is None or not is_equal(v, current_ver):
                continue
        
        # wait rule
        stage = v[1]
        if stage != 'fix':
            released_date = date.fromisoformat(rel['released'])
            days_passed = (today - released_date).days
            if not (days_passed > wait):
                continue
        
        offered.append((rel, v))
    
    # Now determine pick
    # participants: offered releases whose version is not lower than current
    if current_ver is None:
        participants = offered[:]
    else:
        participants = [(rel, v) for rel, v in offered if not is_lower(v, current_ver)]
    
    pick = None
    if participants:
        lines = set(v[0][0] for rel, v in participants)
        if current_ver is not None:
            target_line = min(lines)
        else:
            target_line = max(lines)
        
        line_participants = [(rel, v) for rel, v in participants if v[0][0] == target_line]
        
        # highest version, then highest build
        def pick_key(item):
            rel, v = item
            return (version_key(v), rel['build'])
        
        best = max(line_participants, key=pick_key)
        pick = {"version": best[0]['version'], "build": best[0]['build']}
    
    # sort offered: highest version first, equal versions by build lowest first
    def offered_sort_key(item):
        rel, v = item
        return (version_key(v), rel['build'])
    
    offered_sorted = sorted(offered, key=offered_sort_key, reverse=False)
    # we want highest version first -> reverse by version but build ascending within same version
    # Let's do custom sort: primary key version descending, secondary key build ascending
    offered_sorted = sorted(offered, key=lambda item: (tuple(-x for x in version_key(item[1])[0]), 
                                                         -version_key(item[1])[1], 
                                                         -version_key(item[1])[2],
                                                         item[0]['build']))
    
    offered_list = [{"version": rel['version'], "build": rel['build']} for rel, v in offered_sorted]
    
    return {"offered": offered_list, "pick": pick}
