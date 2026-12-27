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

    # Classify days
    status = {}
    rain_day = {}
    for d in range(1, n_days + 1):
        if d in off:
            status[d] = "off"
        elif rain[d - 1] >= rain_limit:
            status[d] = "rain"
        else:
            status[d] = None  # undetermined; may be rain-delayed

    # Rain-delay: process days in order. delay_left counts remaining delay days.
    delay_left = 0
    for d in range(1, n_days + 1):
        if d in off:
            continue
        if rain[d - 1] >= rain_limit:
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
            "due": z["first_due"],
            "interval": z["interval"],
            "minutes": z["minutes"],
            "flow": z["flow"],
            "covered": z["covered"],
            "last": None,  # day of last watering
        })

    result = []
    for d in range(1, n_days + 1):
        st = status[d]
        if st != "open":
            result.append({"day": d, "status": st, "runs": [], "skipped": [], "put_off": []})
            continue

        # Determine run times for due zones
        due_list = []
        skipped = []
        for idx, z in enumerate(state):
            if z["due"] > d:
                continue
            base = -(-(percent * z["minutes"]) // 100)  # ceil
            if not z["covered"]:
                start_rain_day = 1 if z["last"] is None else z["last"] + 1
                # rain of days start_rain_day .. d inclusive
                total_rain = sum(rain[k - 1] for k in range(start_rain_day, d + 1))
                base -= mpm * total_rain
            run = base
            if run < min_run:
                skipped.append((idx, z["name"]))
                # watered (skipped) on this day
                z["last"] = d
                z["due"] = d + z["interval"]
                continue
            due_list.append((z["due"], run, idx))

        # Sort: earliest due first, longer run first, then zones order
        due_list.sort(key=lambda t: (t[0], -t[1], t[2]))

        placed = []  # (start, end, flow)
        runs = []
        put_off = []
        day_floor = open_t

        for due_day, run, idx in due_list:
            z = state[idx]
            start_candidate = day_floor
            chosen = None
            while True:
                end = start_candidate + run
                if end > close_t:
                    break
                # check constraints over [start_candidate, end)
                # Collect relevant events: points where usage changes
                ok = True
                # check each minute from start_candidate to end-1 is feasible
                # compute at each minute the set of running placed zones
                conflict_at = None
                for t in range(start_candidate, end):
                    cnt = 0
                    flow_sum = z["flow"]
                    for (ps, pe, pf) in placed:
                        if ps <= t < pe:
                            cnt += 1
                            flow_sum += pf
                    cnt += 1
                    if cnt > max_zones or flow_sum > max_flow:
                        conflict_at = t
                        break
                if conflict_at is None:
                    chosen = start_candidate
                    break
                start_candidate = conflict_at + 1
            if chosen is None:
                put_off.append(z["name"])
                continue
            end = chosen + run
            placed.append((chosen, end, z["flow"]))
            runs.append({"zone": z["name"], "start": chosen, "end": end})
            day_floor = chosen
            z["last"] = d
            z["due"] = d + z["interval"]

        skipped.sort(key=lambda t: t[0])
        result.append({
            "day": d,
            "status": "open",
            "runs": runs,
            "skipped": [nm for _, nm in skipped],
            "put_off": put_off,
        })

    return result
