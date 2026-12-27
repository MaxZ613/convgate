def solve(data):
    rules = data.get("rules", [])
    default = data["default"]
    max_gap = data["max_gap"]

    # Resolve protocol for each rule (None means "any" if no prior rule)
    resolved_protocols = []
    prev_proto = None
    for r in rules:
        p = r.get("protocol")
        if p is None:
            p = prev_proto  # could be None -> any
        resolved_protocols.append(p)
        prev_proto = p  # even if rule disabled, protocol chain continues based on listed protocol field value before resolution?
    # Note: "If protocol is null, the rule is for the same protocol as the rule listed just before it,
    # whether or not that rule is switched on." This refers to resolved protocol of previous rule.
    # prev_proto should be the resolved protocol of the previous rule (regardless of enabled).

    def applies_to_protocol(rule_proto, target_proto):
        if rule_proto is None:  # any
            return True
        return rule_proto == target_proto

    def process_protocol(target_proto):
        # For each port 1..65535, determine state
        # decision: 'open'/'close'/None, limit tracking, deciding rule number
        # We need per-port processing but that's 65535 * up to 100 rules = 6.5M ops, fine within 5s probably
        
        N = 65536
        # state arrays
        decided_action = [None] * N  # 'open' or 'close'
        decided_rule = [0] * N  # rule number that decides, 0 = default
        min_limit = [None] * N  # lowest limit among open rules applied (before reset clears)
        has_limit_seen = [False] * N
        finalized = [False] * N

        for idx, r in enumerate(rules):
            rule_num = idx + 1
            rproto = resolved_protocols[idx]
            if not applies_to_protocol(rproto, target_proto):
                continue
            if not r.get("enabled", True):
                continue
            frm = r["from"]
            to = r.get("to")
            if to is None:
                to = frm
            action = r["action"]
            limit = r.get("limit")
            final = r.get("final", False)

            lo = max(frm, 1)
            hi = min(to, 65535)
            if lo > hi:
                continue

            for port in range(lo, hi + 1):
                if finalized[port]:
                    continue
                if action == "reset":
                    decided_action[port] = None
                    decided_rule[port] = 0
                    min_limit[port] = None
                    has_limit_seen[port] = False
                else:
                    decided_action[port] = action
                    decided_rule[port] = rule_num
                    if action == "open" and limit is not None:
                        if not has_limit_seen[port] or limit < min_limit[port]:
                            min_limit[port] = limit
                        has_limit_seen[port] = True
                if final:
                    finalized[port] = True

        # Now determine final open/close/limit/rule for each port
        port_open = [False] * N
        port_limit = [None] * N
        port_rule = [0] * N

        for port in range(1, 65536):
            if decided_action[port] == "open":
                port_open[port] = True
                port_limit[port] = min_limit[port] if has_limit_seen[port] else None
                port_rule[port] = decided_rule[port]
            elif decided_action[port] == "close":
                port_open[port] = False
            else:
                # default
                if default == "open":
                    port_open[port] = True
                    port_limit[port] = None
                    port_rule[port] = 0
                else:
                    port_open[port] = False

        return port_open, port_limit, port_rule

    def build_ranges(port_open, port_limit, port_rule):
        # First, find maximal runs of open ports with same limit (strict, no gap merging)
        segments = []  # (start, end, limit)
        port = 1
        while port <= 65535:
            if not port_open[port]:
                port += 1
                continue
            start = port
            lim = port_limit[port]
            end = port
            while end + 1 <= 65535 and port_open[end + 1] and port_limit[end + 1] == lim:
                end += 1
            segments.append([start, end, lim])
            port = end + 1

        # Now try merging segments across gaps if:
        # - same limit
        # - gap size <= max_gap
        # - all ports in gap are closed by default (not by rule) -> meaning decided_action is None and default is close... 
        #   wait default could be open or close. "closed by default" means those ports are closed AND default is close.
        #   Actually the condition: "at most max_gap ports between them, all of them closed by default and none by a rule"
        #   So gap ports must be closed, their closure must come from default (not from a rule deciding close).
        
        merged = True
        while merged:
            merged = False
            new_segments = []
            i = 0
            while i < len(segments):
                if i + 1 < len(segments):
                    s1 = segments[i]
                    s2 = segments[i+1]
                    if s1[2] == s2[2]:
                        gap_start = s1[1] + 1
                        gap_end = s2[0] - 1
                        gap_size = gap_end - gap_start + 1
                        if gap_size <= max_gap:
                            # check all gap ports closed by default
                            ok = True
                            for p in range(gap_start, gap_end + 1):
                                if port_open[p]:
                                    ok = False
                                    break
                                # must be closed by default means rule didn't decide it
                                # we need to know if a rule decided 'close' for it vs default
                                # We'll need extra info passed in
                                if port_rule[p] != -1:  # placeholder, will fix below
                                    pass
                            if ok:
                                new_segments.append([s1[0], s2[1], s1[2]])
                                i += 2
                                merged = True
                                continue
                new_segments.append(segments[i])
                i += 1
            segments = new_segments

        return segments

    def process_full(target_proto):
        port_open, port_limit, port_rule = process_protocol(target_proto)
        
        # Need to track whether closed ports were closed by a rule or by default
        # Let's redo to capture decided_action properly for gap checking
        # We'll recompute decided_action array here for gap logic
        
        N = 65536
        decided_action = [None] * N
        decided_rule = [0] * N
        min_limit = [None] * N
        has_limit_seen = [False] * N
        finalized = [False] * N

        for idx, r in enumerate(rules):
            rule_num = idx + 1
            rproto = resolved_protocols[idx]
            if not applies_to_protocol(rproto, target_proto):
                continue
            if not r.get("enabled", True):
                continue
            frm = r["from"]
            to = r.get("to")
            if to is None:
                to = frm
            action = r["action"]
            limit = r.get("limit")
            final = r.get("final", False)

            lo = max(frm, 1)
            hi = min(to, 65535)
            if lo > hi:
                continue

            for port in range(lo, hi + 1):
                if finalized[port]:
                    continue
                if action == "reset":
                    decided_action[port] = None
                    decided_rule[port] = 0
                    min_limit[port] = None
                    has_limit_seen[port] = False
                else:
                    decided_action[port] = action
                    decided_rule[port] = rule_num
                    if action == "open" and limit is not None:
                        if not has_limit_seen[port] or limit < min_limit[port]:
                            min_limit[port] = limit
                        has_limit_seen[port] = True
                if final:
                    finalized[port] = True

        closed_by_rule = [False] * N
        for port in range(1, 65536):
            if decided_action[port] == "close":
                closed_by_rule[port] = True

        # Build base segments (strict same limit, open only)
        segments = []
        port = 1
        while port <= 65535:
            if not port_open[port]:
                port += 1
                continue
            start = port
            lim = port_limit[port]
            end = port
            while end + 1 <= 65535 and port_open[end + 1] and port_limit[end + 1] == lim:
                end += 1
            segments.append([start, end, lim])
            port = end + 1

        # Merge segments across gaps
        changed = True
        while changed:
            changed = False
            new_segments = []
            i = 0
            while i < len(segments):
                if i + 1 < len(segments):
                    s1 = segments[i]
                    s2 = segments[i+1]
                    if s1[2] == s2[2]:
                        gap_start = s1[1] + 1
                        gap_end = s2[0] - 1
                        gap_size = gap_end - gap_start + 1
                        if gap_size <= max_gap:
                            ok = True
                            for p in range(gap_start, gap_end + 1):
                                if port_open[p] or closed_by_rule[p]:
                                    ok = False
                                    break
                            if ok:
                                new_segments.append([s1[0], s2[1], s1[2]])
                                i += 2
                                changed = True
                                continue
                new_segments.append(segments[i])
                i += 1
            segments = new_segments

        # For each final range, determine the deciding rule: count open ports per rule number within [from,to]
        result_ranges = []
        total_open = 0
        for seg in segments:
            s, e, lim = seg
            counts = {}
            for p in range(s, e + 1):
                if port_open[p]:
                    total_open += 1
                    rn = port_rule[p]
                    counts[rn] = counts.get(rn, 0) + 1
            # pick rule with max count, tie -> highest rule number
            best_rule = max(counts.items(), key=lambda kv: (kv[1], kv[0]))[0]
            result_ranges.append({"from": s, "to": e, "limit": lim, "rule": best_rule})

        return {"open": total_open, "ranges": result_ranges}

    tcp_result = process_full("tcp")
    udp_result = process_full("udp")

    return {"tcp": tcp_result, "udp": udp_result}
