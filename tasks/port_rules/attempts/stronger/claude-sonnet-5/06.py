def solve(data):
    rules = data["rules"]
    default = data["default"]
    max_gap = data["max_gap"]
    
    N = 65535
    
    # Determine protocol for each rule (handling null protocol inheritance)
    rule_protocols = []
    prev_proto = None
    for r in rules:
        p = r.get("protocol")
        if p is None:
            p = prev_proto if prev_proto is not None else "any"
        rule_protocols.append(p)
        prev_proto = r.get("protocol")  # note: prev becomes this rule's raw protocol (could be null)
        # but per spec: "same protocol as rule listed just before it, whether or not switched on"
        # if that one is null too, continue up chain. So prev_proto should track raw value for chain purposes,
        # but for resolution we need effective. Let's redo with a cleaner approach below.
    
    # Redo protocol resolution properly: walk forward, each rule's protocol is either explicit or inherited from previous rule's resolved protocol
    resolved_protocols = []
    prev_resolved = None
    for r in rules:
        p = r.get("protocol")
        if p is not None:
            resolved = p
        else:
            if prev_resolved is not None:
                resolved = prev_resolved
            else:
                resolved = "any"
        resolved_protocols.append(resolved)
        prev_resolved = resolved
    
    def applies_to_protocol(rule_proto, target_proto):
        if rule_proto == "any":
            return True
        return rule_proto == target_proto
    
    def process_protocol(target_proto):
        # per port state: decided (bool - open/close), limit_min (or None sentinel), deciding_rule_num
        # We'll compute via sweep since ranges are large; use event-based approach with sorted boundaries.
        
        # Build list of (start, end, rule_index(1-based), action, limit, final) for rules applying to this protocol and enabled
        intervals = []
        for i, r in enumerate(rules):
            if not r.get("enabled", True):
                continue
            rp = resolved_protocols[i]
            if not applies_to_protocol(rp, target_proto):
                continue
            frm = r["from"]
            to = r["to"]
            if to is None:
                to = frm
            intervals.append((frm, to, i+1, r["action"], r.get("limit"), r.get("final", False)))
        
        if not intervals:
            # all ports default
            is_open_default = (default == "open")
            return simulate_simple(is_open_default)
        
        # Collect boundary points
        points = set([1, N+1])
        for frm, to, idx, action, limit, final in intervals:
            points.add(frm)
            points.add(to+1)
        points = sorted(points)
        
        results = []  # list of (start, end, is_open, limit, deciding_rule)
        
        for seg_idx in range(len(points)-1):
            seg_start = points[seg_idx]
            seg_end = points[seg_idx+1] - 1
            if seg_start > seg_end:
                continue
            if seg_start < 1 or seg_end > N:
                continue
            
            # Simulate rules in order for this segment (same for all ports in segment since boundaries split by rule ranges)
            is_open = None
            decided_rule = 0
            limits = []  # list of limits from open rules seen since last reset
            final_hit = False
            
            for frm, to, idx, action, limit, final in intervals:
                if final_hit:
                    break
                if frm <= seg_start and seg_end <= to:
                    # applies
                    if action == "reset":
                        is_open = None
                        decided_rule = 0
                        limits = []
                    elif action == "open":
                        is_open = True
                        decided_rule = idx
                        if limit is not None:
                            limits.append(limit)
                    elif action == "close":
                        is_open = False
                        decided_rule = idx
                    if final:
                        final_hit = True
            
            if is_open is None:
                is_open = (default == "open")
                if is_open:
                    decided_rule = 0
                else:
                    decided_rule = 0
            
            if is_open:
                lim = min(limits) if limits else None
            else:
                lim = None
            
            results.append((seg_start, seg_end, is_open, lim, decided_rule))
        
        return results
    
    def simulate_simple(is_open_default):
        if is_open_default:
            return [(1, N, True, None, 0)]
        else:
            return []
    
    def build_output(segments):
        # segments: list of (start, end, is_open, limit, rule) sorted by start, non-overlapping covering relevant parts
        # First compute total open count
        open_count = 0
        open_segs = []
        for s, e, is_open, lim, rule in segments:
            if is_open:
                open_count += (e - s + 1)
                open_segs.append((s, e, lim, rule))
        
        if not open_segs:
            return {"open": 0, "ranges": []}
        
        open_segs.sort()
        
        # Merge adjacent segments with same limit (they should already be adjacent/distinct from close segments)
        # Build initial ranges: group consecutive open_segs with same limit and touching/no gap (gap=0 means touching since all ports covered by segments)
        # Note: segments cover 1..N fully (including closed), so between two open segments with gap, there's closed/default area
        
        # First merge directly touching same-limit open segments into ranges, tracking rule vote counts
        ranges = []  # each: [start, end, limit, {rule: count}]
        for s, e, lim, rule in open_segs:
            if ranges and ranges[-1][1] + 1 == s and ranges[-1][2] == lim:
                ranges[-1][1] = e
                ranges[-1][3][rule] = ranges[-1][3].get(rule, 0) + (e - s + 1)
            else:
                ranges.append([s, e, lim, {rule: e - s + 1}])
        
        # Now need to merge across gaps that are all default-closed, undecided, size <= max_gap, same limit on both sides
        # We need to know for each gap between consecutive ranges, whether it's entirely default (no rule decided) and closed
        # Build a map of segments for closed/default area reference
        all_segs_sorted = sorted(segments)
        
        def gap_is_pure_default(gstart, gend):
            # check all segments overlapping [gstart,gend] are closed and decided by rule 0 (default)
            for s, e, is_open, lim, rule in all_segs_sorted:
                if e < gstart or s > gend:
                    continue
                if is_open:
                    return False
                if rule != 0:
                    return False
            return True
        
        merged = True
        while merged:
            merged = False
            new_ranges = []
            i = 0
            while i < len(ranges):
                if i+1 < len(ranges):
                    r1 = ranges[i]
                    r2 = ranges[i+1]
                    if r1[2] == r2[2]:
                        gap_start = r1[1] + 1
                        gap_end = r2[0] - 1
                        gap_size = gap_end - gap_start + 1
                        if gap_size <= max_gap and gap_is_pure_default(gap_start, gap_end):
                            # merge
                            new_start = r1[0]
                            new_end = r2[1]
                            new_lim = r1[2]
                            new_votes = dict(r1[3])
                            for k, v in r2[3].items():
                                new_votes[k] = new_votes.get(k, 0) + v
                            new_ranges.append([new_start, new_end, new_lim, new_votes])
                            i += 2
                            merged = True
                            continue
                new_ranges.append(ranges[i])
                i += 1
            ranges = new_ranges
        
        out_ranges = []
        for s, e, lim, votes in ranges:
            best_rule = None
            best_count = -1
            for rule_num, count in votes.items():
                if count > best_count or (count == best_count and rule_num > best_rule):
                    best_count = count
                    best_rule = rule_num
            out_ranges.append({"from": s, "to": e, "limit": lim, "rule": best_rule})
        
        return {"open": open_count, "ranges": out_ranges}
    
    tcp_segments = process_protocol("tcp")
    udp_segments = process_protocol("udp")
    
    tcp_out = build_output(tcp_segments)
    udp_out = build_output(udp_segments)
    
    return {"tcp": tcp_out, "udp": udp_out}
