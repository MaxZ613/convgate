from datetime import date

def parse_version(s):
    if '-' in s:
        numpart, stagepart = s.split('-', 1)
    else:
        numpart, stagepart = s, None
    parts = [int(p) for p in numpart.split('.')]
    while len(parts) < 4:
        parts.append(0)
    if stagepart is None:
        stage_name = None
        counter = 1
    else:
        # extract trailing digits
        i = len(stagepart)
        while i > 0 and stagepart[i-1].isdigit():
            i -= 1
        stage_name = stagepart[:i]
        counter_str = stagepart[i:]
        counter = int(counter_str) if counter_str else 1
    return parts, stage_name, counter

STAGE_RANK = {'preview': 0, 'beta': 1, 'rc': 2, None: 3, 'fix': 4}

def version_key(v):
    parts, stage_name, counter = parse_version(v)
    return (tuple(parts), STAGE_RANK[stage_name], counter)

def is_unfinished(v):
    parts, stage_name, counter = parse_version(v)
    return stage_name in ('preview', 'beta', 'rc')

def num_parts_written(v):
    if '-' in v:
        numpart = v.split('-', 1)[0]
    else:
        numpart = v
    return len(numpart.split('.'))

def solve(data):
    releases = data["releases"]
    limits = data["limits"]
    current = data["current"]
    today_s = data["today"]
    wait = data["wait"]
    
    today = date.fromisoformat(today_s)
    
    from_limits = [l["version"] for l in limits if l["kind"] == "from"]
    
    def meets_limits(v):
        vk = version_key(v)
        for lim in limits:
            kind = lim["kind"]
            V = lim["version"]
            Vk = version_key(V)
            if kind == "from":
                if vk < Vk:
                    return False
            elif kind == "below":
                V_parts, V_stage, V_counter = parse_version(V)
                if vk >= Vk:
                    return False
                if V_stage is None:
                    # unfinished with same number as V also fails
                    v_parts, v_stage, v_counter = parse_version(v)
                    if v_parts == V_parts and v_stage in ('preview', 'beta', 'rc'):
                        return False
            elif kind == "upto":
                n = num_parts_written(V)
                v_parts, v_stage, v_counter = parse_version(v)
                V_parts, V_stage, V_counter = parse_version(V)
                # cut release's number to n parts
                cut_release = tuple(v_parts[:n])
                cut_V = tuple(V_parts[:n])
                if cut_release > cut_V:
                    return False
            elif kind == "not":
                if vk == Vk:
                    return False
        return True
    
    def release_unfinished_allowed(v):
        # unfinished release ruled out unless some from limit has unfinished version with same number
        v_parts, v_stage, v_counter = parse_version(v)
        if v_stage not in ('preview', 'beta', 'rc'):
            return True  # not unfinished, no rule applies
        for V in from_limits:
            V_parts, V_stage, V_counter = parse_version(V)
            if V_stage in ('preview', 'beta', 'rc') and V_parts == v_parts:
                return True
        return False
    
    current_key = version_key(current) if current is not None else None
    
    offered = []
    
    for r in releases:
        v = r["version"]
        build = r["build"]
        released_s = r["released"]
        withdrawn = r["withdrawn"]
        
        if not meets_limits(v):
            continue
        
        v_parts, v_stage, v_counter = parse_version(v)
        is_unf = v_stage in ('preview', 'beta', 'rc')
        
        if is_unf and not release_unfinished_allowed(v):
            continue
        
        if withdrawn:
            if current is None or version_key(v) != current_key:
                continue
        
        if v_stage != 'fix':
            released_date = date.fromisoformat(released_s)
            days_passed = (today - released_date).days
            if not (days_passed > wait):
                continue
        
        offered.append({"version": v, "build": build, "_key": version_key(v), "_parts": v_parts})
    
    # sort offered: highest version first, equal versions by build lowest first
    def sort_key(r):
        return (r["_key"], )
    
    # We need highest version first, among equal versions, lowest build first
    offered_sorted = sorted(offered, key=lambda r: (r["_key"], r["build"]))
    # reverse for version descending but need build ascending within equal version
    # So sort by version descending, but for equal version keep build ascending
    offered_sorted = sorted(offered, key=lambda r: (tuple(-x for x in (0,)),))  # placeholder
    
    # proper approach: sort by build ascending first, then stable sort by version descending
    offered_by_build = sorted(offered, key=lambda r: r["build"])
    offered_final = sorted(offered_by_build, key=lambda r: r["_key"], reverse=True)
    
    offered_output = [{"version": r["version"], "build": r["build"]} for r in offered_final]
    
    # Now determine pick
    # participating: version not lower than current (or all if current is null)
    participating = []
    for r in offered:
        if current is None:
            participating.append(r)
        else:
            if r["_key"] >= current_key:
                participating.append(r)
    
    pick = None
    if participating:
        if current is not None:
            # pick from lowest line that has a participating release
            lines = sorted(set(r["_parts"][0] for r in participating))
            target_line = lines[0]
        else:
            lines = sorted(set(r["_parts"][0] for r in participating))
            target_line = lines[-1]
        
        candidates = [r for r in participating if r["_parts"][0] == target_line]
        # highest version, then highest build
        best = max(candidates, key=lambda r: (r["_key"], r["build"]))
        pick = {"version": best["version"], "build": best["build"]}
    
    return {"offered": offered_output, "pick": pick}
