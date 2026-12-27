import re
from datetime import date

STAGE_ORDER = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}

def parse_version(s):
    m = re.match(r'^(\d+(?:\.\d+){0,3})(?:-([a-z]+)(\d*))?$', s)
    nums = m.group(1).split('.')
    nums = [int(x) for x in nums]
    while len(nums) < 4:
        nums.append(0)
    stage = m.group(2)
    counter_str = m.group(3)
    if stage is None:
        counter = 1
        stage_key = None
    else:
        counter = int(counter_str) if counter_str else 1
        stage_key = stage
    return tuple(nums), stage_key, counter

def num_parts_written(s):
    # number of parts written in the number portion
    m = re.match(r'^(\d+(?:\.\d+){0,3})(?:-([a-z]+)(\d*))?$', s)
    return len(m.group(1).split('.'))

def version_key(s):
    nums, stage_key, counter = parse_version(s)
    return (nums, STAGE_ORDER[stage_key], counter)

def is_unfinished(s):
    _, stage_key, _ = parse_version(s)
    return stage_key in ('preview', 'beta', 'rc')

def versions_equal(a, b):
    return version_key(a) == version_key(b)

def version_lower(a, b):
    return version_key(a) < version_key(b)

def meets_from(release_v, limit_v):
    return not version_lower(release_v, limit_v)

def meets_below(release_v, limit_v):
    r_nums, r_stage, r_counter = parse_version(release_v)
    l_nums, l_stage, l_counter = parse_version(limit_v)
    if version_lower(release_v, limit_v):
        # check special case: if l_stage is None, unfinished versions with same number don't meet
        if l_stage is None:
            if r_nums == l_nums and r_stage in ('preview', 'beta', 'rc'):
                return False
        return True
    else:
        return False

def meets_upto(release_v, limit_v):
    n_parts = num_parts_written(limit_v)
    r_nums, _, _ = parse_version(release_v)
    l_nums, _, _ = parse_version(limit_v)
    r_cut = tuple(r_nums[:n_parts])
    l_cut = tuple(l_nums[:n_parts])
    return r_cut <= l_cut

def meets_not(release_v, limit_v):
    return not versions_equal(release_v, limit_v)

def meets_limit(release_v, limit):
    kind = limit['kind']
    v = limit['version']
    if kind == 'from':
        return meets_from(release_v, v)
    elif kind == 'below':
        return meets_below(release_v, v)
    elif kind == 'upto':
        return meets_upto(release_v, v)
    elif kind == 'not':
        return meets_not(release_v, v)
    return True

def parse_date(s):
    y, m, d = map(int, s.split('-'))
    return date(y, m, d)

def solve(data):
    releases = data['releases']
    limits = data['limits']
    current = data['current']
    today = parse_date(data['today'])
    wait = data['wait']

    from_limits_unfinished_nums = set()
    for lim in limits:
        if lim['kind'] == 'from':
            nums, stage_key, _ = parse_version(lim['version'])
            if stage_key in ('preview', 'beta', 'rc'):
                from_limits_unfinished_nums.add(nums)

    offered = []
    for rel in releases:
        v = rel['version']
        build = rel['build']
        released = parse_date(rel['released'])
        withdrawn = rel['withdrawn']

        # check limits
        ok = True
        for lim in limits:
            if not meets_limit(v, lim):
                ok = False
                break
        if not ok:
            continue

        # unfinished rule
        nums, stage_key, counter = parse_version(v)
        if stage_key in ('preview', 'beta', 'rc'):
            if nums not in from_limits_unfinished_nums:
                continue

        # withdrawn rule
        if withdrawn:
            if current is None or not versions_equal(v, current):
                continue

        # wait rule
        if stage_key != 'fix':
            days_passed = (today - released).days
            if not (days_passed > wait):
                continue

        offered.append(rel)

    # Now determine pick
    # participants: offered releases whose version is not lower than current
    if current is None:
        participants = offered[:]
    else:
        participants = [r for r in offered if not version_lower(r['version'], current)]

    pick = None
    if participants:
        # determine line
        def line_of(v):
            nums, _, _ = parse_version(v)
            return nums[0]

        lines = set(line_of(r['version']) for r in participants)
        if current is not None:
            chosen_line = min(lines)
        else:
            chosen_line = max(lines)

        candidates = [r for r in participants if line_of(r['version']) == chosen_line]

        # highest version, then highest build
        def sort_key(r):
            return (version_key(r['version']), r['build'])

        best = max(candidates, key=sort_key)
        pick = {'version': best['version'], 'build': best['build']}

    # sort offered: highest version first, equal versions by build lowest first
    def offered_sort_key(r):
        return (version_key(r['version']), r['build'])

    offered_sorted = sorted(offered, key=offered_sort_key, reverse=False)
    # we need highest version first -> reverse by version, but build ascending within equal version
    # So sort primarily by version descending, secondarily by build ascending
    offered_sorted = sorted(offered, key=lambda r: (version_key(r['version']), r['build']))
    # now reverse only version ordering while keeping build ascending within same version
    # group by version_key
    from itertools import groupby
    groups = []
    for k, g in groupby(offered_sorted, key=lambda r: version_key(r['version'])):
        groups.append((k, list(g)))
    groups.sort(key=lambda x: x[0], reverse=True)
    final_offered = []
    for k, g in groups:
        final_offered.extend(g)

    offered_out = [{'version': r['version'], 'build': r['build']} for r in final_offered]

    return {'offered': offered_out, 'pick': pick}
