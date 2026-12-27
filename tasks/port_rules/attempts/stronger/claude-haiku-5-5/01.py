def solve(data):
    rules_in = data.get("rules", []) or []
    default_open = data.get("default", "open") == "open"
    max_gap = int(data.get("max_gap", 0))
    MAXP = 65535

    # Resolve protocols (null inherits from previous rule in list, regardless of enabled).
    resolved = []
    prev = None
    for r in rules_in:
        p = r.get("protocol")
        if p is None:
            p = prev if prev is not None else "any"
        prev = p
        resolved.append(p)

    result = {}
    for proto in ("tcp", "udp"):
        # Collect applicable enabled rules with their numbers.
        applicable = []
        for idx, r in enumerate(rules_in):
            if not r.get("enabled", True):
                continue
            p = resolved[idx]
            if p != "any" and p != proto:
                continue
            applicable.append((idx + 1, r))

        # Build per-port state using interval partitioning for efficiency.
        # Breakpoints approach: collect all boundaries.
        bounds = {1, MAXP + 1}
        for _, r in applicable:
            lo = r["from"]
            hi = r.get("to")
            if hi is None:
                hi = lo
            bounds.add(max(1, lo))
            bounds.add(min(MAXP, hi) + 1)
        bounds = sorted(b for b in bounds if 1 <= b <= MAXP + 1)

        # For each segment [bounds[i], bounds[i+1]) compute state.
        # State: decision ("open"/"close"/None), limit (min over open rules, or None),
        # decider rule number (or 0 for default), final flag stopping.
        segments = []  # (start, end_exclusive, is_open, limit, rule)
        for i in range(len(bounds) - 1):
            s = bounds[i]
            e = bounds[i + 1]
            # Process rules for a representative port s.
            decision = None      # "open" / "close" / None
            decider = 0
            limit = None
            has_limit = False
            for num, r in applicable:
                lo = r["from"]
                hi = r.get("to")
                if hi is None:
                    hi = lo
                if not (lo <= s <= hi):
                    continue
                act = r["action"]
                if act == "reset":
                    decision = None
                    decider = 0
                    limit = None
                    has_limit = False
                else:
                    decision = act
                    decider = num
                    if act == "open" and r.get("limit") is not None:
                        if not has_limit or r["limit"] < limit:
                            limit = r["limit"]
                        has_limit = True
                if r.get("final"):
                    break
            if decision is None:
                is_open = default_open
                rule = 0
            else:
                is_open = decision == "open"
                rule = decider
            if is_open:
                segments.append((s, e, True, limit if has_limit else None, rule))
            else:
                segments.append((s, e, False, None, 0))

        # Build per-port info grouped into runs with identical (limit, rule) for open ports.
        # Within a segment, all ports share state; but the rule decides count per port
        # is per-port: each port's rule is the same within a segment, so counts are simple.
        # Deciding rule per port equals `rule` for the segment; a port with rule 0 is default.
        # Build list of open runs: (from, to, limit, rule-count dict per port)
        # Reduce to per-port granularity via segments (each segment homogeneous).
        open_total = 0
        # Gather open ports as contiguous pieces: (start, end_incl, limit, rule)
        pieces = []
        for s, e, is_open, lim, rule in segments:
            if not is_open:
                continue
            length = e - s
            if length <= 0:
                continue
            open_total += length
            pieces.append([s, e - 1, lim, rule, length])

        # Merge adjacent pieces with same limit into raw runs (neighbouring open ports, same limit).
        runs = []
        for pc in pieces:
            if runs and runs[-1]["to"] + 1 == pc[0] and runs[-1]["limit"] == pc[2]:
                runs[-1]["to"] = pc[1]
                runs[-1]["parts"].append((pc[3], pc[4]))
            else:
                runs.append({"from": pc[0], "to": pc[1], "limit": pc[2],
                             "parts": [(pc[3], pc[4])]})

        # Join across gaps: gap ports must all be default-decided (rule 0 segments closed by default).
        # Determine closed-by-default gaps between runs of same limit.
        # Build a helper: for a gap [a, b], check all ports are closed via default and no rule decides.
        def gap_is_default_closed(a, b):
            # ports a..b inclusive; each must be undecided and default closed
            if default_open:
                return False
            for s, e, is_open, lim, rule in segments:
                if e - 1 < a or s > b:
                    continue
                # segment overlapping gap
                if is_open or rule != 0:
                    return False
                # rule==0 and closed: could be default-closed; but closed segments
                # always have rule 0 here, need to distinguish "decided closed" by rule.
            return True

        # Recompute decision-origin for closed segments: we need to know if closed by default.
        closed_default_segs = []
        # Re-derive per-segment whether closed due to no decision.
        # We stored rule=0 for both default-closed and not; redo with flag.
        # Simpler: recompute decided-ness by a second pass.
        decided_flags = []
        for i in range(len(bounds) - 1):
            s = bounds[i]
            e = bounds[i + 1]
            any_decided = False
            for num, r in applicable:
                lo = r["from"]
                hi = r.get("to")
                if hi is None:
                    hi = lo
                if lo <= s <= hi:
                    any_decided = True
                    if r.get("final"):
                        break
            decided_flags.append((s, e, any_decided))

        def gap_ok(a, b):
            if default_open:
                return False
            for s, e, dec in decided_flags:
                if e - 1 < a or s > b:
                    continue
                if dec:
                    return False
            return True

        # Iteratively merge.
        merged = True
        while merged:
            merged = False
            i = 0
            while i < len(runs) - 1:
                a = runs[i]
                b = runs[i + 1]
                gap_a = a["to"] + 1
                gap_b = b["from"] - 1
                gap_len = gap_b - gap_a + 1
                if (a["limit"] == b["limit"] and 0 <= gap_len <= max_gap
                        and gap_len > 0 and gap_ok(gap_a, gap_b)):
                    a["to"] = b["to"]
                    a["parts"] = a["parts"] + [(0, gap_len)] + b["parts"]
                    del runs[i + 1]
                    merged = True
                else:
                    i += 1

        ranges = []
        for run in runs:
            counts = {}
            for rule, cnt in run["parts"]:
                if rule == 0 and cnt == 0:
                    continue
                counts[rule] = counts.get(rule, 0) + cnt
            # Gap parts (added on merge) are default-decided -> rule 0 counts.
            best_rule = 0
            best_cnt = -1
            for rule, cnt in counts.items():
                if cnt > best_cnt or (cnt == best_cnt and rule > best_rule):
                    best_cnt = cnt
                    best_rule = rule
            if best_cnt < 0:
                best_rule = 0
            ranges.append({"from": run["from"], "to": run["to"],
                           "limit": run["limit"], "rule": best_rule})

        result[proto] = {"open": open_total, "ranges": ranges}

    return result
