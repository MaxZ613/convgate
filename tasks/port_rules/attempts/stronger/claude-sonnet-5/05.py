def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]

    # Resolve protocol inheritance
    resolved_protocols = []
    prev = None
    for r in rules:
        p = r.get("protocol")
        if p is None:
            p = prev
        resolved_protocols.append(p)
        prev = p  # whether enabled or not, per spec

    # fill in "any" -> None means any, but for prev chain we keep actual value (could be None meaning any)
    # if p is None at this point (no rule before had a protocol), it's "any"
    for i in range(len(resolved_protocols)):
        if resolved_protocols[i] is None:
            resolved_protocols[i] = "any"

    def process_protocol(proto):
        # port_state[port] = (decision, limit, decided_by_rule_number) decision: 'open','close', or None (default)
        n_ports = 65535
        decision = [None] * (n_ports + 1)  # index 1..65535
        limit = [None] * (n_ports + 1)
        limit_set = [False] * (n_ports + 1)
        decided_rule = [0] * (n_ports + 1)
        final_done = [False] * (n_ports + 1)

        for idx, r in enumerate(rules):
            rule_num = idx + 1
            rp = resolved_protocols[idx]
            if rp != "any" and rp != proto:
                continue
            if not r.get("enabled", True):
                continue

            frm = r["from"]
            to = r.get("to")
            if to is None:
                to = frm

            action = r["action"]
            rlimit = r.get("limit")
            is_final = r.get("final", False)

            lo = max(frm, 1)
            hi = min(to, n_ports)
            if lo > hi:
                continue

            for port in range(lo, hi + 1):
                if final_done[port]:
                    continue

                if action == "reset":
                    decision[port] = None
                    limit[port] = None
                    limit_set[port] = False
                    decided_rule[port] = 0
                elif action == "open":
                    decision[port] = "open"
                    decided_rule[port] = rule_num
                    if rlimit is not None:
                        if not limit_set[port] or rlimit < limit[port]:
                            limit[port] = rlimit
                        limit_set[port] = True
                elif action == "close":
                    decision[port] = "close"
                    decided_rule[port] = rule_num
                    # limit unaffected

                if is_final:
                    final_done[port] = True

        # Now determine final open/closed status per port
        final_open = [False] * (n_ports + 1)
        final_limit = [None] * (n_ports + 1)
        final_rule = [0] * (n_ports + 1)

        for port in range(1, n_ports + 1):
            d = decision[port]
            if d is None:
                # default
                if default == "open":
                    final_open[port] = True
                    final_limit[port] = None
                    final_rule[port] = 0
                else:
                    final_open[port] = False
            elif d == "open":
                final_open[port] = True
                final_limit[port] = limit[port] if limit_set[port] else None
                final_rule[port] = decided_rule[port]
            else:  # close
                final_open[port] = False

        return final_open, final_limit, final_rule

    def build_ranges(final_open, final_limit, final_rule):
        n_ports = 65535
        # Build initial segments: consecutive open ports with same limit
        segments = []  # list of [start, end, limit]
        port = 1
        while port <= n_ports:
            if not final_open[port]:
                port += 1
                continue
            start = port
            lim = final_limit[port]
            while port <= n_ports and final_open[port] and final_limit[port] == lim:
                port += 1
            segments.append([start, port - 1, lim])

        if not segments:
            return 0, []

        # Try merging segments across gaps
        merged = True
        while merged:
            merged = False
            new_segments = []
            i = 0
            while i < len(segments):
                if i + 1 < len(segments):
                    s1 = segments[i]
                    s2 = segments[i+1]
                    gap_start = s1[1] + 1
                    gap_end = s2[0] - 1
                    gap_size = gap_end - gap_start + 1
                    if s1[2] == s2[2] and gap_size <= max_gap:
                        # check all gap ports are closed by default and none by rule
                        ok = True
                        for p in range(gap_start, gap_end + 1):
                            if final_open[p]:
                                ok = False
                                break
                            # must be closed by default means decision is None (not an explicit close rule)
                            # we need decision info - need to check decided_rule or original decision
                            # final_open false - need to check if it was default-close or rule-close
                        if ok:
                            # need additional check: all gap ports closed by default (not by rule)
                            # we'll verify using a helper passed in via closure
                            if all(gap_closed_by_default[p] for p in range(gap_start, gap_end + 1)):
                                new_segments.append([s1[0], s2[1], s1[2]])
                                new_segments.extend(segments[i+2:])
                                merged = True
                                segments = new_segments
                                break
                new_segments.append(segments[i])
                i += 1
            else:
                segments = new_segments

        return segments

    def process_full(proto):
        final_open, final_limit, final_rule = process_protocol(proto)

        # need gap_closed_by_default info: port closed and decision was None (default) not explicit close
        # recompute decision info again (lightweight - reuse logic)
        # We'll redo process_protocol but also return raw decision array
        n_ports = 65535
        decision = [None] * (n_ports + 1)
        limit = [None] * (n_ports + 1)
        limit_set = [False] * (n_ports + 1)
        decided_rule = [0] * (n_ports + 1)
        final_done = [False] * (n_ports + 1)

        for idx, r in enumerate(rules):
            rule_num = idx + 1
            rp = resolved_protocols[idx]
            if rp != "any" and rp != proto:
                continue
            if not r.get("enabled", True):
                continue
            frm = r["from"]
            to = r.get("to")
            if to is None:
                to = frm
            action = r["action"]
            rlimit = r.get("limit")
            is_final = r.get("final", False)
            lo = max(frm, 1)
            hi = min(to, n_ports)
            if lo > hi:
                continue
            for port in range(lo, hi + 1):
                if final_done[port]:
                    continue
                if action == "reset":
                    decision[port] = None
                    limit[port] = None
                    limit_set[port] = False
                    decided_rule[port] = 0
                elif action == "open":
                    decision[port] = "open"
                    decided_rule[port] = rule_num
                    if rlimit is not None:
                        if not limit_set[port] or rlimit < limit[port]:
                            limit[port] = rlimit
                        limit_set[port] = True
                elif action == "close":
                    decision[port] = "close"
                    decided_rule[port] = rule_num
                if is_final:
                    final_done[port] = True

        gap_closed_by_default = [False] * (n_ports + 1)
        for port in range(1, n_ports + 1):
            if not final_open[port] and decision[port] is None:
                gap_closed_by_default[port] = True

        # Build initial segments
        segments = []
        port = 1
        while port <= n_ports:
            if not final_open[port]:
                port += 1
                continue
            start = port
            lim = final_limit[port]
            while port <= n_ports and final_open[port] and final_limit[port] == lim:
                port += 1
            segments.append([start, port - 1, lim])

        if not segments:
            return 0, []

        changed = True
        while changed:
            changed = False
            new_segments = []
            i = 0
            skip_next = False
            while i < len(segments):
                if skip_next:
                    skip_next = False
                    i += 1
                    continue
                if i + 1 < len(segments):
                    s1 = segments[i]
                    s2 = segments[i+1]
                    gap_start = s1[1] + 1
                    gap_end = s2[0] - 1
                    gap_size = gap_end - gap_start + 1
                    if s1[2] == s2[2] and gap_size <= max_gap and gap_size >= 0:
                        ok = all(gap_closed_by_default[p] for p in range(gap_start, gap_end + 1))
                        if ok:
                            new_segments.append([s1[0], s2[1], s1[2]])
                            changed = True
                            i += 2
                            continue
                new_segments.append(segments[i])
                i += 1
            segments = new_segments

        # Count open ports and find deciding rule for each range
        total_open = sum(1 for p in range(1, n_ports+1) if final_open[p])

        ranges_out = []
        for seg in segments:
            s, e, lim = seg
            counts = {}
            for p in range(s, e + 1):
                if final_open[p]:
                    rn = final_rule[p]
                    counts[rn] = counts.get(rn, 0) + 1
            best_rule = max(counts.keys(), key=lambda k: (counts[k], k))
            ranges_out.append({"from": s, "to": e, "limit": lim, "rule": best_rule})

        return total_open, ranges_out

    tcp_open, tcp_ranges = process_full("tcp")
    udp_open, udp_ranges = process_full("udp")

    return {
        "tcp": {"open": tcp_open, "ranges": tcp_ranges},
        "udp": {"open": udp_open, "ranges": udp_ranges}
    }
