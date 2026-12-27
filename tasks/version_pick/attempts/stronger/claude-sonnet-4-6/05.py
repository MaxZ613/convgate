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
        # Returns (parts_tuple_4, stage, counter) where stage is None or string
        if "-" in v_str:
            num_part, stage_part = v_str.split("-", 1)
        else:
            num_part, stage_part = v_str, None
        
        parts = [int(x) for x in num_part.split(".")]
        while len(parts) < 4:
            parts.append(0)
        parts = tuple(parts)
        
        stage = None
        counter = 1
        if stage_part is not None:
            m = re.match(r'^([a-z]+)(\d+)?$', stage_part)
            stage = m.group(1)
            if m.group(2) is not None:
                counter = int(m.group(2))
            else:
                counter = 1
        
        return (parts, stage, counter)
    
    def version_key(parsed):
        parts, stage, counter = parsed
        return (parts, STAGE_ORDER[stage], counter)
    
    def version_lt(a_parsed, b_parsed):
        return version_key(a_parsed) < version_key(b_parsed)
    
    def version_eq(a_parsed, b_parsed):
        return version_key(a_parsed) == version_key(b_parsed)
    
    def is_unfinished(parsed):
        _, stage, _ = parsed
        return stage in ("preview", "beta", "rc")
    
    def num_parts_written(v_str):
        # Count how many parts written in the number portion
        if "-" in v_str:
            num_part = v_str.split("-", 1)[0]
        else:
            num_part = v_str
        return len(num_part.split("."))
    
    def meets_limits(r_parsed, r_str, limits):
        for lim in limits:
            kind = lim["kind"]
            lv_str = lim["version"]
            lv = parse_version(lv_str)
            
            if kind == "from":
                # release >= lv
                if version_lt(r_parsed, lv):
                    return False
            elif kind == "below":
                # release < lv; if lv has no stage, unfinished with same number don't meet it
                lv_parts, lv_stage, lv_counter = lv
                r_parts, r_stage, r_counter = r_parsed
                if lv_stage is None:
                    # unfinished versions with same number as lv don't meet limit
                    if is_unfinished(r_parsed) and r_parts == lv_parts:
                        return False
                # release < lv
                if not version_lt(r_parsed, lv):
                    return False
            elif kind == "upto":
                # release's number cut to len(written parts of lv) <= lv's number cut
                n = num_parts_written(lv_str)
                lv_parts = lv[0][:n]
                r_parts = r_parsed[0][:n]
                if r_parts > lv_parts:
                    return False
            elif kind == "not":
                if version_eq(r_parsed, lv):
                    return False
        return True
    
    # Parse current
    current_parsed = parse_version(current_str) if current_str is not None else None
    
    # Gather from-limit unfinished versions (for unfinished rule)
    from_unfinished_numbers = set()
    for lim in limits:
        if lim["kind"] == "from":
            lv = parse_version(lim["version"])
            if is_unfinished(lv):
                from_unfinished_numbers.add(lv[0])
    
    offered = []
    for r in releases:
        v_str = r["version"]
        v_parsed = parse_version(v_str)
        
        if not meets_limits(v_parsed, v_str, limits):
            continue
        
        # Unfinished rule
        if is_unfinished(v_parsed):
            if v_parsed[0] not in from_unfinished_numbers:
                continue
        
        # Withdrawn rule
        if r["withdrawn"]:
            if current_parsed is None or not version_eq(v_parsed, current_parsed):
                continue
        
        # Wait rule - fix stage doesn't wait
        if v_parsed[1] != "fix":
            rel_date = date.fromisoformat(r["released"])
            if (today - rel_date).days <= wait:
                continue
        
        offered.append(r)
    
    # Sort offered: highest version first, equal versions by build lowest first
    def offered_sort_key(r):
        v = parse_version(r["version"])
        return (-version_key(v)[0][0], tuple(-x for x in version_key(v)[0]), -STAGE_ORDER[v[1]], -v[2], r["build"])
    
    # Sort: highest version first; equal versions by build lowest first
    def offered_cmp_key(r):
        v = parse_version(r["version"])
        vk = version_key(v)
        # negate for descending, but build ascending for equal versions
        return (tuple(-x for x in vk[0]), -vk[1], -vk[2], r["build"])
    
    offered_sorted = sorted(offered, key=offered_cmp_key)
    
    offered_out = [{"version": r["version"], "build": r["build"]} for r in offered_sorted]
    
    # Pick logic
    if current_parsed is None:
        candidates = offered
    else:
        candidates = [r for r in offered if not version_lt(parse_version(r["version"]), current_parsed)]
    
    if not candidates:
        pick = None
    else:
        if current_parsed is None:
            # highest line
            target_line = max(parse_version(r["version"])[0][0] for r in candidates)
        else:
            # lowest line that has a candidate
            target_line = min(parse_version(r["version"])[0][0] for r in candidates)
        
        line_candidates = [r for r in candidates if parse_version(r["version"])[0][0] == target_line]
        
        # Pick highest version, then highest build
        def pick_key(r):
            v = parse_version(r["version"])
            return (version_key(v), r["build"])
        
        best = max(line_candidates, key=pick_key)
        pick = {"version": best["version"], "build": best["build"]}
    
    return {"offered": offered_out, "pick": pick}
