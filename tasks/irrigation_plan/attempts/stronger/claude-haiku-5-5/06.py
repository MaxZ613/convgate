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

    # Determine status of each day
    status = {}
    rain_day = {}
    delay_left = 0
    for d in range(1, n_days + 1):
        is_rain = rain[d - 1] >= rain_limit
        if d in off:
            status[d] = "off"
            # rain on off day still starts a delay; delays count only non-off days
            if is_rain:
                delay_left = rain_delay
            continue
        if is_rain:
            status[d] = "rain"
            delay_left = rain_delay
            continue
        if delay_left > 0:
            status[d] = "rain"
            delay_left -= 1
            continue
        status[d] = "open"

    # zone state
    state = {}
    for z in zones:
        state[z["name"]] = {
            "due": z["first_due"],
            "last": None,  # day last watered
        }

    result = []
    for d in range(1, n_days + 1):
        st = status[d]
        if st != "open":
            result.append({"day": d, "status": st, "runs": [], "skipped": [], "put_off": []})
            continue

        # determine due zones
        due_zones = []
        for idx, z in enumerate(zones):
            s = state[z["name"]]
            if s["due"] <= d:
                # run time
                base = -(-percent * z["minutes"] // 100)
                if z["covered"]:
                    run = base
                else:
                    if s["last"] is None:
                        rsum = sum(rain[0:d])
                    else:
                        # rain of days after last, up to and including d
                        rsum = sum(rain[s["last"]:d])
                    run = base - mpm * rsum
                due_zones.append((s["due"], run, idx, z))

        # sort: earliest due first, longer run first, then zones order
        due_zones.sort(key=lambda t: (t[0], -t[1], t[2]))

        skipped = []
        todo = []
        for due, run, idx, z in due_zones:
            if run < min_run:
                skipped.append(z["name"])
                # counts as watered today
                state[z["name"]]["last"] = d
                state[z["name"]]["due"] = d + z["interval"]
            else:
                todo.append((due, run, idx, z))

        runs = []
        put_off = []
        placed = []  # list of (start, end, flow)
        day_start = open_t

        for due, run, idx, z in todo:
            start = max(open_t, day_start)
            ok = False
            while True:
                end = start + run
                if end > close_t:
                    break
                # check constraints over [start, end)
                # candidate feasibility: check at each event time within interval
                events = {start}
                for (ps, pe, pf) in placed:
                    if ps >= start and ps < end:
                        events.add(ps)
                    if pe >= start and pe < end:
                        events.add(pe)
                feasible = True
                for t in sorted(events):
                    cnt = 0
                    flow = 0
                    for (ps, pe, pf) in placed:
                        if ps <= t < pe:
                            cnt += 1
                            flow += pf
                    if cnt + 1 > max_zones or flow + z["flow"] > max_flow:
                        feasible = False
                        break
                if feasible:
                    ok = True
                    break
                # advance start: next end time of placed zones after start
                nxt = None
                for (ps, pe, pf) in placed:
                    if pe > start and (nxt is None or pe < nxt):
                        nxt = pe
                if nxt is None:
                    break
                start = nxt
            if ok:
                end = start + run
                placed.append((start, end, z["flow"]))
                runs.append({"zone": z["name"], "start": start, "end": end})
                day_start = start
                state[z["name"]]["last"] = d
                state[z["name"]]["due"] = d + z["interval"]
            else:
                put_off.append(z["name"])

        result.append({"day": d, "status": "open", "runs": runs,
                       "skipped": skipped, "put_off": put_off})

    return result
