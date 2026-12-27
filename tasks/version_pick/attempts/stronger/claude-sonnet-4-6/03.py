def solve(data):
    import re
    from datetime import date, timedelta
    
    releases = data["releases"]
    limits = data["limits"]
    current_str = data["current"]
    today_str = data["today"]
    wait = data["wait"]
    
    today = date.fromisoformat(today_str)
    
    STAGE_ORDER = {"preview": 0, "beta": 1, "rc": 2, None: 3, "fix": 4}
    
    def parse_version(v_str):
        # Returns (parts_tuple_4, stage_name, stage_counter, original_string)
        m = re.match(r'^(\d+(?:\.\d+){0,3})(?:-([a-z]+?)(\d*))?$', v_str)
        if not m:
            raise ValueError(f"Invalid version: {v_str}")
        num_part = m.group(1)
        stage_name = m.group(2)  # None if no stage
        stage_ctr_str = m.group(3)  # '' if no counter, None if no stage
        
        parts = [int(x) for x in num_part.split('.')]
        while len(parts) < 4:
            parts.append(0)
        parts = tuple(parts)
        
        if stage_name is None:
            stage_counter = 1
        else:
            stage_counter = int(stage_ctr_str) if stage_ctr_str else 1
        
        return (parts, stage_name, stage_counter, v_str)
    
    def version_key(pv):
        parts, stage_name, stage_counter, _ = pv
        return (parts, STAGE_ORDER[stage_name], stage_counter)
    
    def cmp_versions(a, b):
        ka = version_key(a)
        kb = version_key(b)
        if ka < kb: return -1
        if ka > kb: return 1
        return 0
    
    def is_unfinished(pv):
        return pv[1] in ("preview", "beta", "rc")
    
    def num_parts_written(v_str):
        # Count how many parts are written in the version string (before any stage)
        m = re.match(r'^(\d+(?:\.\d+){0,3})', v_str)
        return len(m.group(1).split('.'))
    
    # Parse all releases
    parsed_releases = []
    for r in releases:
        pv = parse_version(r["version"])
        parsed_releases.append((pv, r))
    
    # Parse limits
    parsed_limits = []
    for lim in limits:
        pv = parse_version(lim["version"])
        parsed_limits.append((lim["kind"], pv, lim["version"]))
    
    # Parse current
    current_pv = parse_version(current_str) if current_str is not None else None
    
    def meets_limits(pv, r_str):
        for kind, lim_pv, lim_str in parsed_limits:
            cmp = cmp_versions(pv, lim_pv)
            if kind == "from":
                if cmp < 0:
                    return False
            elif kind == "below":
                lim_stage = lim_pv[1]
                if lim_stage is None:
                    # unfinished versions with same number also don't meet
                    if pv[0] == lim_pv[0] and is_unfinished(pv):
                        return False
                if cmp >= 0:
                    return False
            elif kind == "upto":
                # Cut release's number to as many parts as written in V
                n = num_parts_written(lim_str)
                lim_parts_cut = lim_pv[0][:n]
                rel_parts_cut = pv[0][:n]
                if rel_parts_cut > lim_parts_cut:
                    return False
            elif kind == "not":
                if cmp == 0:
                    return False
        return True
    
    def is_on_offer(pv, r):
        # Must meet all limits
        if not meets_limits(pv, r["version"]):
            return False
        # Unfinished check
        if is_unfinished(pv):
            allowed = any(
                kind == "from" and is_unfinished(lim_pv) and lim_pv[0] == pv[0]
                for kind, lim_pv, _ in parsed_limits
            )
            if not allowed:
                return False
        # Withdrawn check
        if r["withdrawn"]:
            if current_pv is None or cmp_versions(pv, current_pv) != 0:
                return False
        # Wait check (fix stage doesn't wait)
        if pv[1] != "fix":
            rel_date = date.fromisoformat(r["released"])
            days_passed = (today - rel_date).days
            if days_passed <= wait:
                return False
        return True
    
    offered = []
    for pv, r in parsed_releases:
        if is_on_offer(pv, r):
            offered.append((pv, r))
    
    # Sort offered: highest version first, equal versions by build lowest first
    def offered_sort_key(item):
        pv, r = item
        return (version_key(pv), r["build"])
    
    offered.sort(key=offered_sort_key, reverse=True)
    # For equal versions, we want lowest build first - need stable approach
    # Sort by version desc, then build asc
    offered.sort(key=lambda x: ([-k for k in version_key(x[0])], x[1]["build"]))
    # Actually let me redo this properly
    offered.sort(key=lambda x: (version_key(x[0]), x[1]["build"]))
    offered.reverse()
    # Now equal versions are highest build first, but we want lowest build first for equal versions
    # Re-sort: primary = version desc, secondary = build asc
    from functools import cmp_to_key
    def offered_cmp(a, b):
        c = cmp_versions(a[0], b[0])
        if c != 0: return -c  # higher version first
        # equal version: lower build first
        return a[1]["build"] - b[1]["build"]
    offered.sort(key=cmp_to_key(offered_cmp))
    
    # Pick
    if current_pv is not None:
        candidates = [(pv, r) for pv, r in offered if cmp_versions(pv, current_pv) >= 0]
    else:
        candidates = list(offered)
    
    pick = None
    if candidates:
        if current_pv is not None:
            # lowest line that has a candidate
            target_line = min(pv[0][0] for pv, r in candidates)
        else:
            # highest line
            target_line = max(pv[0][0] for pv, r in candidates)
        
        line_candidates = [(pv, r) for pv, r in candidates if pv[0][0] == target_line]
        # Pick highest version, highest build among equals
        def pick_key(item):
            pv, r = item
            return (version_key(pv), r["build"])
        pick_item = max(line_candidates, key=pick_key)
        pick = {"version": pick_item[1]["version"], "build": pick_item[1]["build"]}
    
    offered_out = [{"version": r["version"], "build": r["build"]} for pv, r in offered]
    
    return {"offered": offered_out, "pick": pick}
