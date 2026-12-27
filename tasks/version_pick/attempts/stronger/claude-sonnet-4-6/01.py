import re
from datetime import date, timedelta

def solve(data):
    releases = data["releases"]
    limits = data["limits"]
    current_str = data["current"]
    today_str = data["today"]
    wait = data["wait"]
    
    today = date.fromisoformat(today_str)
    
    def parse_version(v):
        # Returns (number_parts as 4-tuple, stage_order, counter, written_parts_count)
        stage_order_map = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}
        m = re.fullmatch(r'(\d+(?:\.\d+){0,3})(?:-(preview|beta|rc|fix)(\d{1,2})?)?', v)
        if not m:
            raise ValueError(f"Invalid version: {v}")
        num_str = m.group(1)
        stage = m.group(2)
        counter_str = m.group(3)
        
        parts = [int(x) for x in num_str.split('.')]
        written_parts = len(parts)
        while len(parts) < 4:
            parts.append(0)
        
        counter = int(counter_str) if counter_str else 1
        stage_order = stage_order_map[stage]
        
        return (tuple(parts), stage_order, counter, written_parts, stage)
    
    def version_key(parsed):
        # For comparison: (number_parts, stage_order, counter)
        return (parsed[0], parsed[1], parsed[2])
    
    def versions_equal(p1, p2):
        return version_key(p1) == version_key(p2)
    
    def version_lt(p1, p2):
        return version_key(p1) < version_key(p2)
    
    def is_unfinished(parsed):
        return parsed[4] in ('preview', 'beta', 'rc')
    
    def meets_limits(rel_parsed, limits_parsed):
        for lim in limits_parsed:
            kind = lim['kind']
            lv = lim['parsed']
            if kind == 'from':
                if version_lt(rel_parsed, lv):
                    return False
            elif kind == 'below':
                lv_stage = lv[4]
                if lv_stage is None:
                    # unfinished with same number don't meet limit either
                    if rel_parsed[0] == lv[0] and is_unfinished(rel_parsed):
                        return False
                    if not version_lt(rel_parsed, lv):
                        return False
                else:
                    if not version_lt(rel_parsed, lv):
                        return False
            elif kind == 'upto':
                # Cut release number to written parts of V
                wp = lv[3]
                rel_cut = rel_parsed[0][:wp]
                lv_cut = lv[0][:wp]
                if rel_cut > lv_cut:
                    return False
            elif kind == 'not':
                if versions_equal(rel_parsed, lv):
                    return False
        return True
    
    def days_between(d1_str, d2):
        d1 = date.fromisoformat(d1_str)
        return (d2 - d1).days
    
    # Parse current
    current_parsed = parse_version(current_str) if current_str else None
    
    # Parse all limit versions
    limits_parsed = []
    for lim in limits:
        lp = dict(lim)
        lp['parsed'] = parse_version(lim['version'])
        limits_parsed.append(lp)
    
    # Find unfinished versions from 'from' limits
    from_unfinished_numbers = set()
    for lim in limits_parsed:
        if lim['kind'] == 'from' and is_unfinished(lim['parsed']):
            from_unfinished_numbers.add(lim['parsed'][0])
    
    # Process releases
    parsed_releases = []
    for rel in releases:
        rp = parse_version(rel['version'])
        parsed_releases.append((rel, rp))
    
    # Determine on offer
    on_offer = []
    for rel, rp in parsed_releases:
        if not meets_limits(rp, limits_parsed):
            continue
        # Unfinished rule
        if is_unfinished(rp) and rp[0] not in from_unfinished_numbers:
            continue
        # Withdrawn rule
        if rel['withdrawn']:
            if current_parsed is None or not versions_equal(rp, current_parsed):
                continue
        # Wait rule (fix stage doesn't wait)
        if rp[4] != 'fix':
            if days_between(rel['released'], today) <= wait:
                continue
        on_offer.append((rel, rp))
    
    # Sort offered: highest version first, equal versions by build lowest first
    def offer_sort_key(item):
        rel, rp = item
        return (version_key(rp), rel['build'])
    
    on_offer_sorted = sorted(on_offer, key=offer_sort_key, reverse=True)
    # For equal versions, build lowest first - need stable sort adjustment
    # reverse=True reverses build too, so re-sort with custom key
    on_offer_sorted = sorted(on_offer, key=lambda x: (version_key(x[1]), -x[0]['build']), reverse=True)
    # Highest version first, within equal versions lowest build first
    on_offer_sorted = sorted(on_offer, key=lambda x: (tuple(-p for p in version_key(x[1])[0]), -version_key(x[1])[1], -version_key(x[1])[2], x[0]['build']))
    
    offered = [{"version": r['version'], "build": r['build']} for r, rp in on_offer_sorted]
    
    # Pick: releases on offer not lower than current
    if current_parsed is None:
        candidates = on_offer[:]
    else:
        candidates = [(r, rp) for r, rp in on_offer if not version_lt(rp, current_parsed)]
    
    pick = None
    if candidates:
        if current_parsed is None:
            # Pick from highest line
            lines = [rp[0][0] for _, rp in candidates]
            target_line = max(lines)
        else:
            lines = [rp[0][0] for _, rp in candidates]
            target_line = min(lines)
        
        line_candidates = [(r, rp) for r, rp in candidates if rp[0][0] == target_line]
        # Pick highest version, then highest build
        best = max(line_candidates, key=lambda x: (version_key(x[1]), x[0]['build']))
        pick = {"version": best[0]['version'], "build": best[0]['build']}
    
    return {"offered": offered, "pick": pick}
