def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]

    # Resolve protocol for each rule (inheriting from previous rule's resolved protocol)
    resolved_protocols = []
    prev = None
    for r in rules:
        p = r["protocol"]
        if p is None:
            p = prev  # may be None
        resolved_protocols.append(p)
        prev = p

    # expand to actual protocol set per rule
    def protos_for(p):
        if p is None or p == "any":
            return ("tcp", "udp")
        return (p,)

    results = {}

    for proto in ("tcp", "udp"):
        # for each port 1..65535 determine: is_open, limit, deciding_rule_number
        # process port by port but track only applicable rules per protocol first
        applicable_rules = []
        for idx, r in enumerate(rules):
            rp = resolved_protocols[idx]
            if proto in protos_for(rp):
                applicable_rules.append((idx + 1, r))  # rule number, rule

        n_ports = 65535
        is_open = [False] * (n_ports + 1)  # 1-indexed
        limit = [None] * (n_ports + 1)
        decider = [0] * (n_ports + 1)  # rule number that decides, 0 = default

        for port in range(1, n_ports + 1):
            # state: decided action (open/close/None), limits list, deciding rule num, final flag
            cur_action = None
            cur_limits = []
            cur_decider = 0
            stop = False
            for rule_num, r in applicable_rules:
                if stop:
                    break
                if not r["enabled"]:
                    continue
                frm = r["from"]
                to = r["to"]
                if to is None:
                    to = frm
                if not (frm <= port <= to):
                    continue
                action = r["action"]
                if action == "reset":
                    cur_action = None
                    cur_limits = []
                    cur_decider = 0
                elif action == "open":
                    cur_action = "open"
                    cur_decider = rule_num
                    lim = r.get("limit")
                    if lim is not None:
                        cur_limits.append(lim)
                elif action == "close":
                    cur_action = "close"
                    cur_decider = rule_num
                if r.get("final"):
                    stop = True

            if cur_action == "open":
                final_open = True
            elif cur_action == "close":
                final_open = False
            else:
                final_open = (default == "open")
                if final_open:
                    cur_decider = 0
                else:
                    cur_decider = 0

            if final_open and cur_action is None:
                cur_decider = 0

            is_open[port] = final_open
            if final_open:
                if cur_limits:
                    limit[port] = min(cur_limits)
                else:
                    limit[port] = None
                decider[port] = cur_decider if cur_action is not None else 0
            else:
                limit[port] = None
                decider[port] = 0

        # Now build initial segments: consecutive ports with same (is_open, limit)
        # We only care about open segments, but need to know about closed gaps for merging
        segments = []  # list of (start, end, is_open, limit)
        p = 1
        while p <= n_ports:
            start = p
            o = is_open[p]
            l = limit[p] if o else None
            q = p
            while q + 1 <= n_ports and is_open[q+1] == o and (limit[q+1] if is_open[q+1] else None) == l:
                q += 1
            segments.append([start, q, o, l])
            p = q + 1

        # Merge: look for pattern open(limit L) - closed gap (small, all default, no rule-closed) - open(limit L)
        # "closed by default and none by a rule" means for every port in gap, decider==0 and is_open false (by default meaning)
        # Actually default close means cur_action was None and default=="close". We need to check all gap ports: not open, and decided by nothing (no rule set action at all, meaning they fall to default)
        
        # We need to know, for a closed port, whether it was closed purely by default (no rule decided it) 
        # cur_action is None -> closed by default (if default=="close")
        # cur_action == "close" -> closed by a rule
        
        closed_by_rule = [False] * (n_ports + 1)
        # recompute cur_action info - redo tracking lightly, let's store cur_action array
        # Let's redo loop but store cur_action too
        cur_action_arr = [None] * (n_ports + 1)
        for port in range(1, n_ports + 1):
            cur_action = None
            cur_decider = 0
            stop = False
            for rule_num, r in applicable_rules:
                if stop:
                    break
                if not r["enabled"]:
                    continue
                frm = r["from"]
                to = r["to"]
                if to is None:
                    to = frm
                if not (frm <= port <= to):
                    continue
                action = r["action"]
                if action == "reset":
                    cur_action = None
                elif action == "open":
                    cur_action = "open"
                elif action == "close":
                    cur_action = "close"
                if r.get("final"):
                    stop = True
            cur_action_arr[port] = cur_action

        for port in range(1, n_ports + 1):
            closed_by_rule[port] = (cur_action_arr[port] == "close")

        # Now merge segments
        merged = True
        while merged:
            merged = False
            new_segments = []
            i = 0
            while i < len(segments):
                seg = segments[i]
                if i + 2 < len(segments):
                    nxt_gap = segments[i+1]
                    nxt_seg = segments[i+2]
                    if (seg[2] and nxt_seg[2] and not nxt_gap[2] and
                        seg[3] == nxt_seg[3]):
                        gap_len = nxt_gap[1] - nxt_gap[0] + 1
                        if gap_len <= max_gap:
                            # check all gap ports closed by default (not by rule)
                            all_default = all(not closed_by_rule[pt] for pt in range(nxt_gap[0], nxt_gap[1] + 1))
                            if all_default:
                                # merge seg, gap, nxt_seg into one open segment
                                merged_seg = [seg[0], nxt_seg[1], True, seg[3]]
                                new_segments.append(merged_seg)
                                new_segments.extend(segments[i+3:])
                                merged = True
                                break
                new_segments.append(seg)
                i += 1
            segments = new_segments

        # collect open segments as ranges
        open_count = 0
        ranges = []
        for seg in segments:
            if seg[2]:
                open_count += (seg[1] - seg[0] + 1)
                # count among ports in this merged range which were actually open vs just gap-filled
                # need to find deciding rule: most open ports decided
                counts = {}
                for pt in range(seg[0], seg[1] + 1):
                    if is_open[pt]:
                        d = decider[pt]
                        counts[d] = counts.get(d, 0) + 1
                best_rule = 0
                best_count = -1
                for d, c in counts.items():
                    if c > best_count or (c == best_count and d > best_rule):
                        if c > best_count or (c == best_count and d > best_rule):
                            best_count = c
                            best_rule = d
                ranges.append({
                    "from": seg[0],
                    "to": seg[1],
                    "limit": seg[3],
                    "rule": best_rule
                })

        results[proto] = {"open": open_count, "ranges": ranges}

    return results
