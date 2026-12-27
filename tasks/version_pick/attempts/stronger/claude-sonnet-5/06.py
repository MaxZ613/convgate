import re
from datetime import date

STAGE_ORDER = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}

def parse_version(s):
    m = re.match(r'^(\d+(?:\.\d+){0,3})(?:-([a-z]+)(\d*))?$', s)
    nums_str, stage, counter_str = m.groups()
    parts = [int(x) for x in nums_str.split('.')]
    parts = parts + [0] * (4 - len(parts))
    nparts = len(nums_str.split('.'))
    if stage is None:
        counter = 1
        stage_key = None
    else:
        counter = int(counter_str) if counter_str else 1
        stage_key = stage
    return {'parts': parts, 'nparts': nparts, 'stage': stage_key, 'counter': counter}

def version_key(v):
    # for ordering comparisons (number, stage, counter)
    return (tuple(v['parts']), STAGE_ORDER[v['stage']], v['counter'])

def cmp_version(a, b):
    ka = version_key(a)
    kb = version_key(b)
    if ka < kb: return -1
    if ka > kb: return 1
    return 0

def is_unfinished(v):
    return v['stage'] in ('preview', 'beta', 'rc')

def meets_from(rv, lv):
    return cmp_version(rv, lv) >= 0

def meets_below(rv, lv):
    c = cmp_version(rv, lv)
    if c < 0:
        return True
    if c == 0:
        return False
    # rv > lv in full comparison, but need special check for unfinished with same number
    if lv['stage'] is None:
        if rv['parts'] == lv['parts'] and is_unfinished(rv):
            return False
    return False

def meets_upto(rv, lv):
    n = lv['nparts']
    rv_cut = rv['parts'][:n]
    lv_cut = lv['parts'][:n]
    return tuple(rv_cut) <= tuple(lv_cut)

def meets_not(rv, lv):
    return cmp_version(rv, lv) != 0

def versions_equal(a, b):
    return cmp_version(a, b) == 0

def solve(data):
    releases = data['releases']
    limits = data['limits']
    current_str = data['current']
    today_str = data['today']
    wait = data['wait']

    today = date.fromisoformat(today_str)
    current_v = parse_version(current_str) if current_str else None

    parsed_limits = []
    for lim in limits:
        lv = parse_version(lim['version'])
        parsed_limits.append((lim['kind'], lv))

    from_limits_unfinished = []
    for kind, lv in parsed_limits:
        if kind == 'from' and is_unfinished(lv):
            from_limits_unfinished.append(tuple(lv['parts']))

    offered = []

    for rel in releases:
        rv = parse_version(rel['version'])
        
        # check limits
        ok = True
        for kind, lv in parsed_limits:
            if kind == 'from':
                if not meets_from(rv, lv):
                    ok = False
                    break
            elif kind == 'below':
                if not meets_below(rv, lv):
                    ok = False
                    break
            elif kind == 'upto':
                if not meets_upto(rv, lv):
                    ok = False
                    break
            elif kind == 'not':
                if not meets_not(rv, lv):
                    ok = False
                    break
        if not ok:
            continue

        # unfinished rule
        if is_unfinished(rv):
            allowed = tuple(rv['parts']) in from_limits_unfinished
            if not allowed:
                continue

        # withdrawn rule
        if rel['withdrawn']:
            if current_v is not None and versions_equal(rv, current_v):
                pass
            else:
                continue

        # wait rule
        if rv['stage'] != 'fix':
            released_date = date.fromisoformat(rel['released'])
            days_passed = (today - released_date).days
            if not (days_passed > wait):
                continue

        offered.append((rv, rel))

    # Now determine participation in pick: version not lower than current
    participating = []
    for rv, rel in offered:
        if current_v is None:
            participating.append((rv, rel))
        else:
            if cmp_version(rv, current_v) >= 0:
                participating.append((rv, rel))

    pick = None
    if participating:
        if current_v is not None:
            # lowest line among participating
            lines = [rv['parts'][0] for rv, rel in participating]
            target_line = min(lines)
        else:
            lines = [rv['parts'][0] for rv, rel in participating]
            target_line = max(lines)

        candidates = [(rv, rel) for rv, rel in participating if rv['parts'][0] == target_line]

        # highest version, then highest build
        def sort_key(item):
            rv, rel = item
            return (version_key(rv), rel['build'])

        candidates.sort(key=sort_key, reverse=True)
        best_rv, best_rel = candidates[0]
        pick = {'version': best_rel['version'], 'build': best_rel['build']}

    # Build offered list: highest version first, equal versions by build lowest first
    def offered_sort_key(item):
        rv, rel = item
        return (version_key(rv), -rel['build'])

    offered_sorted = sorted(offered, key=offered_sort_key, reverse=True)
    
    # reverse=True with the -build trick: need version desc, but for equal versions build asc
    # Let's redo properly
    offered_sorted = sorted(offered, key=lambda item: (version_key(item[0]), item[1]['build']))
    offered_sorted.reverse()
    # now within equal version groups, build is descending, but we want ascending
    # fix by grouping
    result_offered = []
    i = 0
    while i < len(offered_sorted):
        j = i
        while j < len(offered_sorted) and version_key(offered_sorted[j][0]) == version_key(offered_sorted[i][0]):
            j += 1
        group = offered_sorted[i:j]
        group.sort(key=lambda item: item[1]['build'])
        result_offered.extend(group)
        i = j

    offered_out = [{'version': rel['version'], 'build': rel['build']} for rv, rel in result_offered]

    return {'offered': offered_out, 'pick': pick}
