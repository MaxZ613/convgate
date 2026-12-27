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
    return tuple(parts), stage_key, counter

def version_sort_key(v):
    parts, stage, counter = parse_version(v)
    return (parts, STAGE_ORDER[stage], counter)

def compare(v1, v2):
    k1 = version_sort_key(v1)
    k2 = version_sort_key(v2)
    if k1 < k2:
        return -1
    elif k1 > k2:
        return 1
    return 0

def is_unfinished(v):
    parts, stage, counter = parse_version(v)
    return stage in ('preview', 'beta', 'rc')

def same_number(v1, v2):
    p1, _, _ = parse_version(v1)
    p2, _, _ = parse_version(v2)
    return p1 == p2

def meets_limit(release_version, limit):
    kind = limit['kind']
    V = limit['version']
    if kind == 'from':
        return compare(release_version, V) >= 0
    elif kind == 'below':
        c = compare(release_version, V)
        if c < 0:
            return True
        if c == 0:
            return False
        # c > 0, but maybe equal via unfinished same-number rule
        _, vstage, _ = parse_version(V)
        if vstage is None:
            if same_number(release_version, V) and is_unfinished(release_version):
                return False
        return False
    elif kind == 'upto':
        # cut release's number to as many parts as written in V
        vparts_str = V.split('-')[0].split('.')
        n = len(vparts_str)
        r_full, _, _ = parse_version(release_version)
        v_full, _, _ = parse_version(V)
        r_cut = r_full[:n]
        v_cut = v_full[:n]
        return r_cut <= v_cut
    elif kind == 'not':
        return compare(release_version, V) != 0
    return True

def solve(data):
    releases = data['releases']
    limits = data['limits']
    current = data['current']
    today = date.fromisoformat(data['today'])
    wait = data['wait']
    
    from_limits = [l for l in limits if l['kind'] == 'from']
    
    offered = []
    for rel in releases:
        v = rel['version']
        build = rel['build']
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
            allowed = False
            for lim in from_limits:
                lv = lim['version']
                if is_unfinished(lv) and same_number(lv, v):
                    allowed = True
                    break
            if not allowed:
                continue
        
        # withdrawn rule
        if rel['withdrawn']:
            if current is None or compare(v, current) != 0:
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
        return (version_sort_key(rel['version']), rel['build'])
    
    # We need highest version first -> descending version, but for equal versions ascending build
    offered_sorted = sorted(offered, key=lambda r: (version_sort_key(r['version']), r['build']))
    # reverse for version descending, but need build ascending within same version
    # Let's do: sort by build ascending first (stable), then sort by version descending (stable sort preserves order for equal keys)
    offered_by_build = sorted(offered, key=lambda r: r['build'])
    offered_final = sorted(offered_by_build, key=lambda r: version_sort_key(r['version']), reverse=True)
    
    offered_output = [{"version": r['version'], "build": r['build']} for r in offered_final]
    
    # Now determine pick
    # participants: on offer AND version >= current (or all if current is None)
    participants = []
    for rel in offered:
        v = rel['version']
        if current is None or compare(v, current) >= 0:
            participants.append(rel)
    
    pick = None
    if participants:
        lines = set()
        for rel in participants:
            parts, _, _ = parse_version(rel['version'])
            lines.add(parts[0])
        
        if current is not None:
            target_line = min(lines)
        else:
            target_line = max(lines)
        
        line_participants = [r for r in participants if parse_version(r['version'])[0][0] == target_line]
        
        # highest version, then highest build
        def pick_key(r):
            return (version_sort_key(r['version']), r['build'])
        
        best = max(line_participants, key=pick_key)
        pick = {"version": best['version'], "build": best['build']}
    
    return {"offered": offered_output, "pick": pick}
