import re
from datetime import date

STAGE_ORDER = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}

def parse_version(s):
    m = re.match(r'^(\d+(?:\.\d+){0,3})(?:-([a-z]+)(\d+)?)?$', s)
    nums_str, stage, counter = m.group(1), m.group(2), m.group(3)
    parts = [int(x) for x in nums_str.split('.')]
    while len(parts) < 4:
        parts.append(0)
    if stage is None:
        stage_val = None
        counter_val = 1
    else:
        stage_val = stage
        counter_val = int(counter) if counter else 1
    return (tuple(parts), stage_val, counter_val)

def version_key(v):
    parts, stage, counter = v
    return (parts, STAGE_ORDER[stage], counter)

def is_unfinished(v):
    return v[1] in ('preview', 'beta', 'rc')

def vcompare(v1, v2):
    k1, k2 = version_key(v1), version_key(v2)
    if k1 < k2: return -1
    if k1 > k2: return 1
    return 0

def meets_from(rv, lv):
    return vcompare(rv, lv) >= 0

def meets_below(rv, lv):
    lparts, lstage, lcounter = lv
    rparts, rstage, rcounter = rv
    if lstage is None:
        if rparts == lparts and is_unfinished(rv):
            return False
        return vcompare(rv, lv) < 0
    else:
        return vcompare(rv, lv) < 0

def meets_upto(rv, lv):
    n = len(lv[3]) if False else None
    # need original written parts count for lv - handled outside
    pass

def meets_not(rv, lv):
    return vcompare(rv, lv) != 0

def parse_version_written_parts(s):
    m = re.match(r'^(\d+(?:\.\d+){0,3})(?:-([a-z]+)(\d+)?)?$', s)
    nums_str = m.group(1)
    return len(nums_str.split('.'))

def solve(data):
    releases = data['releases']
    limits = data['limits']
    current_str = data['current']
    today_str = data['today']
    wait = data['wait']

    today = date.fromisoformat(today_str)
    current_v = parse_version(current_str) if current_str else None

    limit_objs = []
    for lim in limits:
        v = parse_version(lim['version'])
        wparts = parse_version_written_parts(lim['version'])
        limit_objs.append({'kind': lim['kind'], 'v': v, 'wparts': wparts})

    from_limits_unfinished = [l['v'] for l in limit_objs if l['kind']=='from' and is_unfinished(l['v'])]

    rel_info = []
    for r in releases:
        v = parse_version(r['version'])
        rel_info.append({
            'version_str': r['version'],
            'v': v,
            'build': r['build'],
            'released': date.fromisoformat(r['released']),
            'withdrawn': r['withdrawn'],
        })

    def meets_all_limits(rv):
        for l in limit_objs:
            kind = l['kind']
            lv = l['v']
            if kind == 'from':
                if not meets_from(rv, lv):
                    return False
            elif kind == 'below':
                if not meets_below(rv, lv):
                    return False
            elif kind == 'upto':
                n = l['wparts']
                rparts = rv[0][:n]
                lparts = lv[0][:n]
                if rparts > lparts:
                    return False
            elif kind == 'not':
                if not meets_not(rv, lv):
                    return False
        return True

    offered = []
    for ri in rel_info:
        rv = ri['v']
        if not meets_all_limits(rv):
            continue
        # unfinished rule
        if is_unfinished(rv):
            ok = False
            for fv in from_limits_unfinished:
                if fv[0] == rv[0]:
                    ok = True
                    break
            if not ok:
                continue
        # withdrawn rule
        if ri['withdrawn']:
            if current_v is not None and vcompare(rv, current_v) == 0:
                pass
            else:
                continue
        # wait rule
        if rv[1] != 'fix':
            days_passed = (today - ri['released']).days
            if not (days_passed > wait):
                continue
        offered.append(ri)

    # sort offered: highest version first, equal versions by build lowest first
    def offered_sort_key(ri):
        return (version_key(ri['v']), )

    # need: highest version first -> descending version_key; equal versions by build ascending
    offered_sorted = sorted(offered, key=lambda ri: (version_key(ri['v']), ri['build']))
    # group by version equality, reverse groups but keep build ascending within group
    # since version_key is a total order consistent with equality defined (no stage ambiguity issues
    # because our vcompare uses version_key directly, equal version_key means equal versions)
    offered_sorted_desc = sorted(offered, key=lambda ri: version_key(ri['v']), reverse=True)
    # but need build ascending within same version - let's do stable sort trick
    offered_sorted_build = sorted(offered, key=lambda ri: ri['build'])
    offered_final = sorted(offered_sorted_build, key=lambda ri: version_key(ri['v']), reverse=True)

    offered_output = [{'version': ri['version_str'], 'build': ri['build']} for ri in offered_final]

    # pick
    participants = []
    for ri in offered:
        rv = ri['v']
        if current_v is None:
            participants.append(ri)
        else:
            if vcompare(rv, current_v) >= 0:
                participants.append(ri)

    pick = None
    if participants:
        lines = set(ri['v'][0][0] for ri in participants)
        if current_v is not None:
            target_line = min(lines)
        else:
            target_line = max(lines)
        line_parts = [ri for ri in participants if ri['v'][0][0] == target_line]
        # highest version, then highest build
        best = max(line_parts, key=lambda ri: (version_key(ri['v']), ri['build']))
        pick = {'version': best['version_str'], 'build': best['build']}

    return {'offered': offered_output, 'pick': pick}
