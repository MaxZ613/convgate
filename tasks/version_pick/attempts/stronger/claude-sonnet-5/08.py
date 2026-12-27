import re
from datetime import date

STAGE_ORDER = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}

def parse_version(s):
    m = re.match(r'^(\d+(?:\.\d+){0,3})(?:-([a-z]+)(\d+)?)?$', s)
    num_str, stage, counter = m.group(1), m.group(2), m.group(3)
    parts = [int(x) for x in num_str.split('.')]
    while len(parts) < 4:
        parts.append(0)
    counter = int(counter) if counter else 1
    return tuple(parts), stage, counter

def written_parts_count(s):
    m = re.match(r'^(\d+(?:\.\d+){0,3})', s)
    return len(m.group(1).split('.'))

def version_key(v):
    parts, stage, counter = parse_version(v)
    return (parts, STAGE_ORDER[stage], counter)

def is_unfinished(v):
    _, stage, _ = parse_version(v)
    return stage in ('preview', 'beta', 'rc')

def vequal(a, b):
    return version_key(a) == version_key(b)

def vless(a, b):
    return version_key(a) < version_key(b)

def meets_limit(release_version, limit):
    kind = limit['kind']
    V = limit['version']
    if kind == 'from':
        return not vless(release_version, V)
    elif kind == 'below':
        if vless(release_version, V):
            return True
        # check same number, V has no stage, release unfinished
        _, vstage, _ = parse_version(V)
        if vstage is None:
            rparts, rstage, _ = parse_version(release_version)
            vparts, _, _ = parse_version(V)
            if rparts == vparts and rstage in ('preview', 'beta', 'rc'):
                return False
        return False
    elif kind == 'upto':
        n = written_parts_count(V)
        vparts, _, _ = parse_version(V)
        rparts, _, _ = parse_version(release_version)
        r_cut = tuple(rparts[:n])
        v_cut = tuple(vparts[:n])
        return r_cut <= v_cut
    elif kind == 'not':
        return not vequal(release_version, V)
    return True

def solve(data):
    releases = data['releases']
    limits = data['limits']
    current = data['current']
    today = date.fromisoformat(data['today'])
    wait = data['wait']
    
    from_limits_unfinished_numbers = set()
    for lim in limits:
        if lim['kind'] == 'from':
            parts, stage, _ = parse_version(lim['version'])
            if stage in ('preview', 'beta', 'rc'):
                from_limits_unfinished_numbers.add(parts)
    
    offered = []
    for rel in releases:
        v = rel['version']
        # check all limits
        ok = True
        for lim in limits:
            if not meets_limit(v, lim):
                ok = False
                break
        if not ok:
            continue
        
        # unfinished rule
        if is_unfinished(v):
            parts, _, _ = parse_version(v)
            if parts not in from_limits_unfinished_numbers:
                continue
        
        # withdrawn rule
        if rel['withdrawn']:
            if current is None or not vequal(v, current):
                continue
        
        # wait rule
        _, stage, _ = parse_version(v)
        if stage != 'fix':
            released_date = date.fromisoformat(rel['released'])
            days_passed = (today - released_date).days
            if not (days_passed > wait):
                continue
        
        offered.append(rel)
    
    # sort offered: highest version first, equal versions by build lowest first
    def offered_sort_key(rel):
        return (version_key(rel['version']), rel['build'])
    
    # We want highest version first -> reverse by version key, but equal versions lowest build first
    # So sort by (-version_key doesn't work for tuples easily), use custom comparator via negation trick
    # Instead sort ascending by version then by build, then reverse only the version grouping
    
    import functools
    def cmp(a, b):
        ka = version_key(a['version'])
        kb = version_key(b['version'])
        if ka != kb:
            # higher version first
            return -1 if ka > kb else 1
        else:
            # lower build first
            return -1 if a['build'] < b['build'] else (1 if a['build'] > b['build'] else 0)
    
    offered_sorted = sorted(offered, key=functools.cmp_to_key(cmp))
    
    offered_output = [{"version": rel['version'], "build": rel['build']} for rel in offered_sorted]
    
    # Pick
    participating = []
    for rel in offered:
        v = rel['version']
        if current is None:
            participating.append(rel)
        else:
            if not vless(v, current):
                participating.append(rel)
    
    pick = None
    if participating:
        lines = {}
        for rel in participating:
            parts, _, _ = parse_version(rel['version'])
            line = parts[0]
            lines.setdefault(line, []).append(rel)
        
        if current is not None:
            chosen_line = min(lines.keys())
        else:
            chosen_line = max(lines.keys())
        
        candidates = lines[chosen_line]
        # highest version, then highest build
        def pick_key(rel):
            return (version_key(rel['version']), rel['build'])
        
        best = max(candidates, key=pick_key)
        pick = {"version": best['version'], "build": best['build']}
    
    return {"offered": offered_output, "pick": pick}
