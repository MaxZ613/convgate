import re
from datetime import date

STAGE_ORDER = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}

def parse_version(s):
    m = re.match(r'^(\d+(?:\.\d+){0,3})(?:-([a-z]+)(\d*))?$', s)
    num_str, stage, counter = m.group(1), m.group(2), m.group(3)
    parts = [int(x) for x in num_str.split('.')]
    while len(parts) < 4:
        parts.append(0)
    if stage is None:
        stage_key = None
        counter_val = 1
    else:
        stage_key = stage
        counter_val = int(counter) if counter else 1
    return (parts, stage_key, counter_val)

def version_key(v):
    parts, stage, counter = v
    return (parts, STAGE_ORDER[stage], counter)

def is_unfinished(v):
    parts, stage, counter = v
    return stage in ('preview', 'beta', 'rc')

def parse_date(s):
    y, m, d = map(int, s.split('-'))
    return date(y, m, d)

def written_parts_count(s):
    # number of parts written in the number portion (before stage)
    m = re.match(r'^(\d+(?:\.\d+){0,3})', s)
    num_str = m.group(1)
    return len(num_str.split('.'))

def meets_limit(rel_v, rel_str, limit):
    kind = limit['kind']
    V = parse_version(limit['version'])
    
    if kind == 'from':
        return version_key(rel_v) >= version_key(V)
    elif kind == 'below':
        v_parts, v_stage, v_counter = V
        if version_key(rel_v) < version_key(V):
            # check special case: if V has no stage, unfinished with same number don't meet
            if v_stage is None:
                r_parts, r_stage, r_counter = rel_v
                if r_parts == v_parts and r_stage in ('preview', 'beta', 'rc'):
                    return False
            return True
        else:
            return False
    elif kind == 'upto':
        n = written_parts_count(limit['version'])
        r_parts, r_stage, r_counter = rel_v
        v_parts, v_stage, v_counter = V
        cut_r = tuple(r_parts[:n])
        cut_v = tuple(v_parts[:n])
        return cut_r <= cut_v
    elif kind == 'not':
        return version_key(rel_v) != version_key(V)
    return True

def solve(data):
    releases = data['releases']
    limits = data['limits']
    current_str = data['current']
    today = parse_date(data['today'])
    wait = data['wait']
    
    current_v = parse_version(current_str) if current_str else None
    
    parsed_releases = []
    for r in releases:
        v = parse_version(r['version'])
        parsed_releases.append({
            'version_str': r['version'],
            'version': v,
            'build': r['build'],
            'released': parse_date(r['released']),
            'withdrawn': r['withdrawn'],
        })
    
    # Determine from-limits with unfinished versions (number parts)
    from_unfinished_numbers = set()
    for limit in limits:
        if limit['kind'] == 'from':
            V = parse_version(limit['version'])
            if is_unfinished(V):
                from_unfinished_numbers.add(tuple(V[0]))
    
    offered = []
    for r in parsed_releases:
        v = r['version']
        # check all limits
        ok = True
        for limit in limits:
            if not meets_limit(v, r['version_str'], limit):
                ok = False
                break
        if not ok:
            continue
        
        # Rule out unfinished unless from-limit matches
        if is_unfinished(v):
            if tuple(v[0]) not in from_unfinished_numbers:
                continue
        
        # Rule out withdrawn unless equal to current
        if r['withdrawn']:
            if current_v is None or version_key(v) != version_key(current_v):
                continue
        
        # Wait rule
        parts, stage, counter = v
        if stage != 'fix':
            days_passed = (today - r['released']).days
            if days_passed <= wait:
                continue
        
        offered.append(r)
    
    # Now determine pick
    # participants: offered releases whose version >= current (or all if current is None)
    if current_v is None:
        participants = offered[:]
    else:
        participants = [r for r in offered if version_key(r['version']) >= version_key(current_v)]
    
    pick = None
    if participants:
        lines = set(r['version'][0][0] for r in participants)
        if current_v is not None:
            chosen_line = min(lines)
        else:
            chosen_line = max(lines)
        
        line_participants = [r for r in participants if r['version'][0][0] == chosen_line]
        
        # highest version, then highest build
        def sort_key(r):
            return (version_key(r['version']), r['build'])
        
        best = max(line_participants, key=sort_key)
        pick = {'version': best['version_str'], 'build': best['build']}
    
    # Build offered output: highest version first, ties by build lowest first
    def offered_sort_key(r):
        return (version_key(r['version']), -r['build'])
    
    offered_sorted = sorted(offered, key=offered_sort_key, reverse=True)
    
    # Wait, need: highest version first, within equal versions, lowest build first
    # reverse=True on version_key descending, but build ascending within same version
    # Let's redo properly
    
    def offered_sort_key2(r):
        return (version_key(r['version']), r['build'])
    
    # sort ascending by (version, build), then reverse only version part... 
    # Simplest: sort by version descending (primary), then build ascending (secondary)
    offered_sorted = sorted(offered, key=lambda r: (tuple(-x for x in version_key(r['version'])[0]),
                                                      -version_key(r['version'])[1],
                                                      -version_key(r['version'])[2],
                                                      r['build']))
    
    offered_out = [{'version': r['version_str'], 'build': r['build']} for r in offered_sorted]
    
    return {'offered': offered_out, 'pick': pick}
