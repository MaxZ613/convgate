def solve(data):
    rules = data.get("rules", [])
    default = data["default"]
    max_gap = data["max_gap"]

    N = 65535

    # Resolve protocol inheritance
    resolved_protocols = []
    prev_proto = None
    for r in rules:
        p = r.get("protocol")
        if p is None:
            p = prev_proto  # prev_proto may be None -> means 'any' eventually
        resolved_protocols.append(p)
        prev_proto = p

    # Now convert None (no previous rule resolved) to 'any'
    final_protocols = []
    for p in resolved_protocols:
        if p is None:
            final_protocols.append("any")
        else:
            final_protocols.append(p)

    def process_protocol(proto_name):
        # state per port (1-indexed, use 0..N-1 for ports 1..65535)
        # decided: bool, is_open: bool, decider_rule: int (0 = default), limits: list collected
        is_open = [False] * (N + 1)  # index by port
        decided = [False] * (N + 1)
        decider_rule = [0] * (N + 1)
        limits_list = [None] * (N + 1)  # will store list of limits encountered (for min calc) - use min tracking instead
        min_limit = [None] * (N + 1)
        final_locked = [False] * (N + 1)

        for idx, r in enumerate(rules):
            rule_num = idx + 1
            if not r.get("enabled", True):
                continue
            rp = final_protocols[idx]
            if rp != "any" and rp != proto_name:
                continue
            frm = r["from"]
            to = r.get("to")
            if to is None:
                to = frm
            action = r["action"]
            limit = r.get("limit")
            final = r.get("final", False)

            lo = max(frm, 1)
            hi = min(to, N)
            if lo > hi:
                continue

            for port in range(lo, hi + 1):
                if final_locked[port]:
                    continue
                if action == "reset":
                    decided[port] = False
                    is_open[port] = False
                    decider_rule[port] = 0
                    min_limit[port] = None
                elif action == "open":
                    decided[port] = True
                    is_open[port] = True
                    decider_rule[port] = rule_num
                    if limit is not None:
                        if min_limit[port] is None:
                            min_limit[port] = limit
                        else:
                            min_limit[port] = min(min_limit[port], limit)
                elif action == "close":
                    decided[port] = True
                    is_open[port] = False
                    decider_rule[port] = rule_num
                    # limit unaffected (close doesn't have limit per spec)
                if final:
                    final_locked[port] = True

        # apply default
        final_open = [False] * (N + 1)
        final_limit = [None] * (N + 1)
        final_rule = [0] * (N + 1)  # which rule decided (0 = default)

        for port in range(1, N + 1):
            if decided[port]:
                if is_open[port]:
                    final_open[port] = True
                    final_limit[port] = min_limit[port]
                    final_rule[port] = decider_rule[port]
                else:
                    final_open[port] = False
            else:
                if default == "open":
                    final_open[port] = True
                    final_limit[port] = None
                    final_rule[port] = 0
                else:
                    final_open[port] = False

        return final_open, final_limit, final_rule

    def build_ranges(final_open, final_limit, final_rule):
        # First, build initial segments of consecutive open ports with same limit
        segments = []  # each: (from, to, limit)
        port = 1
        while port <= N:
            if final_open[port]:
                start = port
                lim = final_limit[port]
                end = port
                p2 = port + 1
                while p2 <= N and final_open[p2] and final_limit[p2] == lim:
                    end = p2
                    p2 += 1
                segments.append([start, end, lim])
                port = p2
            else:
                port += 1

        if not segments:
            return [], 0

        # Now try merging segments across gaps that are:
        # - same limit on both sides
        # - gap length <= max_gap
        # - all ports in gap are closed by default (not decided) 
        # Need to check: all ports in the gap must be "closed by default and none by a rule"
        # i.e., final_open[p] is False AND decided[p] is False for all p in gap (since decided ports that are closed count as "closed by a rule")
        # We didn't keep 'decided' outside; let's recompute decided status separately.
        # We'll pass decided array too - let's restructure: build_ranges needs decided info.
        return segments, None

    def build_ranges_full(final_open, final_limit, final_rule, decided_arr):
        port = 1
        segments = []
        while port <= N:
            if final_open[port]:
                start = port
                lim = final_limit[port]
                end = port
                p2 = port + 1
                while p2 <= N and final_open[p2] and final_limit[p2] == lim:
                    end = p2
                    p2 += 1
                segments.append([start, end, lim])
                port = p2
            else:
                port += 1

        if not segments:
            return []

        # merge pass: iterate through adjacent segments, check gap condition
        merged = [segments[0]]
        for seg in segments[1:]:
            prev = merged[-1]
            gap_start = prev[1] + 1
            gap_end = seg[0] - 1
            gap_len = gap_end - gap_start + 1 if gap_end >= gap_start else 0
            can_merge = False
            if prev[2] == seg[2] and gap_len <= max_gap:
                # check all gap ports are closed by default (not decided, and final_open false - already guaranteed since not open)
                ok = True
                for p in range(gap_start, gap_end + 1):
                    if decided_arr[p]:
                        ok = False
                        break
                if ok:
                    can_merge = True
            if can_merge:
                prev[1] = seg[1]
                # limit stays same (prev[2] == seg[2])
            else:
                merged.append(seg)

        return merged

    def compute_rule_for_range(start, end, final_rule, final_open):
        # count decided ports per rule number among open ports in [start,end]
        counts = {}
        for p in range(start, end + 1):
            if final_open[p]:
                r = final_rule[p]
                counts[r] = counts.get(r, 0) + 1
        # pick highest count, tie-> highest rule number
        best_rule = None
        best_count = -1
        for r, c in counts.items():
            if c > best_count or (c == best_count and r > best_rule):
                best_count = c
                best_rule = r
        return best_rule

    result = {}
    for proto_name in ("tcp", "udp"):
        final_open, final_limit, final_rule = process_protocol(proto_name)

        # recompute decided_arr for gap-merging check
        # decided means: a rule applied and decided (open or close), not default
        # We need to recompute this since process_protocol didn't return it; let's recompute via final_rule != 0 OR (final_rule==0 but it was explicitly rule 0 meaning default)
        # Actually final_rule[port] = 0 means default decided it (either because no rule touched it, or reset left it undecided)
        # So decided_arr[port] = (final_rule[port] != 0) for open ports, but for closed ports we also need to know if decided by rule.
        # Let's recompute decided_arr properly by rerunning simulation tracking 'decided' flag directly.

        decided_arr = [False] * (N + 1)
        # Rerun simulation minimally to get decided flag (not is_open display, but whether a rule decided, post reset)
        final_locked = [False] * (N + 1)
        dec = [False] * (N + 1)
        for idx, r in enumerate(rules):
            if not r.get("enabled", True):
                continue
            rp = final_protocols[idx]
            if rp != "any" and rp != proto_name:
                continue
            frm = r["from"]
            to = r.get("to")
            if to is None:
                to = frm
            lo = max(frm, 1)
            hi = min(to, N)
            if lo > hi:
                continue
            action = r["action"]
            final = r.get("final", False)
            for port in range(lo, hi + 1):
                if final_locked[port]:
                    continue
                if action == "reset":
                    dec[port] = False
                else:
                    dec[port] = True
                if final:
                    final_locked[port] = True

        decided_arr = dec

        ranges = build_ranges_full(final_open, final_limit, final_rule, decided_arr)

        open_count = 0
        out_ranges = []
        for seg in ranges:
            start, end, lim = seg
            cnt = 0
            for p in range(start, end + 1):
                if final_open[p]:
                    cnt += 1
            open_count += cnt
            rule_for_range = compute_rule_for_range(start, end, final_rule, final_open)
            out_ranges.append({
                "from": start,
                "to": end,
                "limit": lim,
                "rule": rule_for_range
            })

        result[proto_name] = {"open": open_count, "ranges": out_ranges}

    return result
