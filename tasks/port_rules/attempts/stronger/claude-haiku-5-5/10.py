def solve(data):
    rules_in = data.get("rules", []) or []
    default = data.get("default", "close")
    max_gap = data.get("max_gap", 0)

    # Resolve protocols (null inherits from previous rule, regardless of enabled).
    resolved = []
    prev_proto = "any"
    for r in rules_in:
        p = r.get("protocol")
        if p is None:
            p = prev_proto
        prev_proto = p
        resolved.append((r, p))

    result = {}
    for proto in ("tcp", "udp"):
        # Build per-port applicable rules efficiently via interval processing.
        # Collect breakpoints from enabled rules applying to this protocol.
        applicable = []
        for idx, (r, p) in enumerate(resolved):
            if not r.get("enabled", True):
                continue
            if p == "any" or p == proto:
                lo = r["from"]
                hi = r["to"] if r.get("to") is not None else r["from"]
                applicable.append((idx + 1, lo, hi, r))

        points = {1, 65536}
        for _, lo, hi, _ in applicable:
            points.add(lo)
            points.add(hi + 1)
        pts = sorted(p for p in points if 1 <= p <= 65536)

        # For each segment [a, b) compute state: (decision, decided_by_rule, limit, is_open_decided)
        segments = []  # list of (a, b, open_bool, rule_num, limit)
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            # Rules covering port a (segment is uniform).
            state_open = None  # None = undecided
            decider = 0
            limit = None
            limit_set = False
            limit_min = None
            for num, lo, hi, r in applicable:
                if not (lo <= a <= hi):
                    continue
                act = r.get("action")
                if act == "reset":
                    state_open = None
                    decider = 0
                    limit_min = None
                elif act == "open":
                    state_open = True
                    decider = num
                    if r.get("limit") is not None:
                        if limit_min is None or r["limit"] < limit_min:
                            limit_min = r["limit"]
                elif act == "close":
                    state_open = False
                    decider = num
                if r.get("final"):
                    break
            if state_open is None:
                is_open = (default == "open")
                rule = 0
            else:
                is_open = state_open
                rule = decider
            segments.append((a, b, is_open, rule, limit_min if is_open else None))

        # Expand into per-port groups of open ports: compress into runs
        # of (start, end, limit, rule_counts). We need per-run rule decision
        # counts for "rule that decides the most open ports".
        # Build open-port runs: consecutive open ports with same limit.
        # Track per segment; within a segment all ports identical.
        open_segs = [(a, b - 1, lim, rule) for (a, b, o, rule, lim) in segments if o]

        # Merge adjacent open segments with same limit into raw runs (ignoring rule
        # for now), keeping per-port rule counts.
        runs = []  # each: [start, end, limit, counts dict rule->count]
        for (a, e, lim, rule) in open_segs:
            cnt = e - a + 1
            if runs and runs[-1][1] + 1 == a and runs[-1][2] == lim:
                runs[-1][1] = e
                runs[-1][3][rule] = runs[-1][3].get(rule, 0) + cnt
            else:
                runs.append([a, e, lim, {rule: cnt}])

        # Determine gaps between consecutive runs: gap is closed-by-default ports only.
        # Gap ports between runs: all closed-by-default with no rule decides.
        # Gap segments are those between runs, which are non-open segments.
        # Joining: if same limit, gap length <= max_gap, and all gap ports are
        # undecided by rules (rule == 0 and closed due to default).
        def gap_ok(prev_end, next_start):
            gap_len = next_start - prev_end - 1
            if gap_len < 0 or gap_len > max_gap:
                return False
            if gap_len == 0:
                return True
            # Check all ports in gap are closed by default (no rule decides).
            for (a, b, o, rule, lim) in segments:
                if b - 1 < prev_end + 1 or a > next_start - 1:
                    continue
                if o or rule != 0:
                    return False
            return True

        merged = []
        for run in runs:
            if merged and merged[-1][2] == run[2] and gap_ok(merged[-1][1], run[0]):
                merged[-1][1] = run[1]
                for k, v in run[3].items():
                    merged[-1][3][k] = merged[-1][3].get(k, 0) + v
            else:
                merged.append([run[0], run[1], run[2], dict(run[3])])

        ranges = []
        total_open = 0
        for start, end, lim, counts in merged:
            # Count open ports in the range (only actual open ports).
            open_count = sum(counts.values())
            total_open += open_count
            best_rule = None
            best_cnt = -1
            for rule, c in counts.items():
                if c > best_cnt or (c == best_cnt and rule > best_rule):
                    best_cnt = c
                    best_rule = rule
            ranges.append({"from": start, "to": end, "limit": lim, "rule": best_rule})

        result[proto] = {"open": total_open, "ranges": ranges}

    return result
