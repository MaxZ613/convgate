def solve(data):
    rules_in = data.get("rules", []) or []
    default_open = data.get("default", "open") == "open"
    max_gap = int(data.get("max_gap", 0))
    MAXP = 65535

    # Resolve protocols (null inherits from previous rule in list, regardless of enabled)
    resolved = []
    prev_proto = "any"
    for r in rules_in:
        p = r.get("protocol")
        if p is None:
            p = prev_proto
        prev_proto = p
        resolved.append((r, p))

    def protos_of(p):
        if p == "any":
            return ["tcp", "udp"]
        return [p]

    result = {}
    for proto in ("tcp", "udp"):
        # per-port state arrays (1-indexed ports)
        n = MAXP + 1
        state = [None] * n        # None = undecided, else "open"/"close"
        rule_of = [0] * n         # rule number deciding the port (0 = default)
        limit_min = [None] * n    # min limit over open rules read
        stopped = [False] * n

        for idx, (r, rp) in enumerate(resolved):
            if not r.get("enabled", True):
                continue
            if proto not in protos_of(rp):
                continue
            num = idx + 1
            lo = int(r["from"])
            hi = r.get("to")
            hi = lo if hi is None else int(hi)
            action = r["action"]
            lim = r.get("limit")
            final = bool(r.get("final", False))
            for port in range(lo, hi + 1):
                if stopped[port]:
                    continue
                if action == "reset":
                    state[port] = None
                    rule_of[port] = 0
                    limit_min[port] = None
                elif action == "open":
                    state[port] = "open"
                    rule_of[port] = num
                    if lim is not None:
                        if limit_min[port] is None or lim < limit_min[port]:
                            limit_min[port] = lim
                else:  # close
                    state[port] = "close"
                    rule_of[port] = num
                if final:
                    stopped[port] = True

        # determine open status for each port
        is_open = [False] * n
        for port in range(1, n):
            if state[port] is None:
                is_open[port] = default_open
            else:
                is_open[port] = state[port] == "open"

        # limit per port (None = no limit) for open ports
        def lim_of(port):
            return limit_min[port] if state[port] == "open" else None

        # Build raw segments of consecutive open ports with same limit
        # Represent each open port's key as limit (None -> sentinel)
        NOLIM = -1
        def key_of(port):
            l = lim_of(port)
            return NOLIM if l is None else l

        open_count = 0
        for port in range(1, n):
            if is_open[port]:
                open_count += 1

        # Build runs of open ports with same key (contiguous ports)
        runs = []  # [start, end, key]
        for port in range(1, n):
            if is_open[port]:
                k = key_of(port)
                if runs and runs[-1][1] == port - 1 and runs[-1][2] == k:
                    runs[-1][1] = port
                else:
                    runs.append([port, port, k])

        # Merge runs across gaps
        # A gap between two runs with same key: ports in between all closed by default
        # (no rule decides) and count <= max_gap.
        def gap_is_default(a, b):
            for p in range(a, b + 1):
                if state[p] is not None:
                    return False
            return True

        merged = []
        for run in runs:
            if merged:
                prev = merged[-1]
                if prev[2] == run[2]:
                    gap_start = prev[1] + 1
                    gap_end = run[0] - 1
                    gap_len = gap_end - gap_start + 1
                    if gap_len <= max_gap and gap_is_default(gap_start, gap_end) and not is_open[gap_start] if gap_len > 0 else True:
                        # gap ports are closed (not open) and undecided
                        if gap_len > 0 and gap_is_default(gap_start, gap_end):
                            prev[1] = run[1]
                            prev.append(("gap", gap_start, gap_end))
                            continue
                        elif gap_len == 0:
                            prev[1] = run[1]
                            continue
                merged.append([run[0], run[1], run[2]])
            else:
                merged.append([run[0], run[1], run[2]])

        # Rebuild ranges with decision rule computed over the range
        ranges = []
        for run in merged:
            start, end, k = run[0], run[1], run[2]
            counts = {}
            for port in range(start, end + 1):
                if is_open[port]:
                    rn = rule_of[port]  # 0 for default
                    counts[rn] = counts.get(rn, 0) + 1
            best_rule = None
            best_cnt = -1
            for rn, c in counts.items():
                if c > best_cnt or (c == best_cnt and rn > best_rule):
                    best_cnt = c
                    best_rule = rn
            limit = None if k == NOLIM else k
            ranges.append({"from": start, "to": end, "limit": limit, "rule": best_rule})

        result[proto] = {"open": open_count, "ranges": ranges}

    return result
