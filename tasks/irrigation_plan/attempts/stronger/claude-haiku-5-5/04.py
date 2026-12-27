def solve(data):
    rain = data["rain"]
    n_days = len(rain)
    off = set(data["off_days"])
    rain_limit = data["rain_limit"]
    rain_delay = data["rain_delay"]
    open_t = data["open"]
    close_t = data["close"]
    max_zones = data["max_zones"]
    max_flow = data["max_flow"]
    percent = data["percent"]
    mpm = data["minutes_per_mm"]
    min_run = data["min_run"]
    zones = data["zones"]

    # Determine day status
    status = {}
    delay_left = 0
    for d in range(1, n_days + 1):
        if d in off:
            status[d] = "off"
            continue
        r = rain[d - 1]
        if r >= rain_limit:
            status[d] = "rain"
            delay_left = rain_delay
            continue
        if delay_left > 0:
            status[d] = "rain"
            delay_left -= 1
            continue
        status[d] = "open"

    # Zone state
    state = []
    for z in zones:
        state.append({
            "name": z["name"],
            "due": z["first_due"],  # next due day
            "interval": z["interval"],
            "minutes": z["minutes"],
            "flow": z["flow"],
            "covered": z["covered"],
            "last": None,  # last watered day
            "due_since": None,
        })

    result = []
    for d in range(1, n_days + 1):
        st = status[d]
        if st != "open":
            result.append({"day": d, "status": st, "runs": [], "skipped": [], "put_off": []})
            continue

        # Find due zones
        due_list = []
        for idx, s in enumerate(state):
            if s["due"] <= d:
                due_list.append(idx)

        # Compute run times
        info = []
        skipped = []
        for idx in due_list:
            s = state[idx]
            base = -(-s["minutes"] * percent // 100)  # ceil
            if not s["covered"]:
                start_day = (s["last"] + 1) if s["last"] is not None else 1
                total_rain = sum(rain[k - 1] for k in range(start_day, d + 1))
                base -= mpm * total_rain
            run = base
            if run < min_run:
                skipped.append(idx)
            else:
                info.append((s["due"], idx, run))

        # Order: due since earliest, then longer run, then zones order
        info.sort(key=lambda t: (t[0], -t[2], t[1]))

        placed = []  # (start, end, flow)
        runs = []
        put_off = []
        last_start = open_t

        def fits(start, end, flow):
            # check for each minute constraint over [start, end)
            # Count concurrency and flow at each event time within interval
            points = {start}
            for (ps, pe, pf) in placed:
                if ps < end and start < pe:
                    if ps > start:
                        points.add(ps)
                    if pe > start and pe < end:
                        points.add(pe)
            for t in sorted(points):
                if t >= end:
                    continue
                cnt = 1
                fl = flow
                for (ps, pe, pf) in placed:
                    if ps <= t < pe:
                        cnt += 1
                        fl += pf
                if cnt > max_zones or fl > max_flow:
                    return False
            return True

        for due_since, idx, run in info:
            s = state[idx]
            start = max(open_t, last_start)
            flow = s["flow"]
            # candidate start times: open_t-based and ends of placed runs
            candidates = {start}
            for (ps, pe, pf) in placed:
                if pe >= start:
                    candidates.add(pe)
            cand_sorted = sorted(c for c in candidates if c >= start)
            chosen = None
            for c in cand_sorted:
                if c + run > close_t:
                    break
                if fits(c, c + run, flow):
                    chosen = c
                    break
            if chosen is None:
                put_off.append(s["name"])
                continue
            end = chosen + run
            placed.append((chosen, end, flow))
            runs.append({"zone": s["name"], "start": chosen, "end": end})
            last_start = chosen
            s["last"] = d
            s["due"] = d + s["interval"]

        # Mark skipped as watered
        for idx in skipped:
            s = state[idx]
            s["last"] = d
            s["due"] = d + s["interval"]

        skipped_names = [state[i]["name"] for i in sorted(skipped)]
        result.append({
            "day": d,
            "status": "open",
            "runs": runs,
            "skipped": skipped_names,
            "put_off": put_off,
        })

    return result
