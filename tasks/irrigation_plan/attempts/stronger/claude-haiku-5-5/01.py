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
            rain_day[d] = True
        else:
            status[d] = None  # to be determined

    # Compute stop days: rain day stops itself if it is not off (rain day status)
    # Delay counted over non-off days following the rain day.
    stopped = set()
    delay_left = 0
    for d in range(1, n_days + 1):
        if d in off:
            continue
        if rain[d - 1] >= rain_limit:
            # rain day
            stopped.add(d)
            delay_left = rain_delay
        else:
            if delay_left > 0:
                stopped.add(d)
                delay_left -= 1
    for d in range(1, n_days + 1):
        if d in off:
            continue
        if d in stopped:
            status[d] = "rain"
        else:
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
            "last": None,  # day last watered
        })

    result = []
    for d in range(1, n_days + 1):
        st = status[d]
        if st != "open":
            result.append({"day": d, "status": st, "runs": [], "skipped": [], "put_off": []})
            continue

        # Determine due zones for this day
        due_zones = []
        for idx, s in enumerate(state):
            if s["due"] <= d:
                # rain since last watering (days after last, up to and including d)
                if s["last"] is None:
                    start_day = 1
                else:
                    start_day = s["last"] + 1
                rain_sum = sum(rain[k - 1] for k in range(start_day, d + 1))
                base = (percent * s["minutes"] + 99) // 100
                if not s["covered"]:
                    run = base - mpm * rain_sum
                else:
                    run = base
                due_zones.append((s["due"], idx, run))

        # Split into skipped and to-place
        skipped_idx = set()
        to_place = []
        for due_day, idx, run in due_zones:
            if run < min_run:
                skipped_idx.add(idx)
            else:
                to_place.append((due_day, idx, run))

        # Order: earliest due day, longer run, then zones order
        to_place.sort(key=lambda t: (t[0], -t[2], t[1]))

        runs = []
        put_off = []
        placed = []  # list of (start, end, flow)
        day_floor = open_t

        for due_day, idx, run in to_place:
            s = state[idx]
            flow = s["flow"]
            start = day_floor
            ok = False
            while True:
                end = start + run
                if end > close_t:
                    break
                # check constraints over [start, end)
                # candidate times: start itself and ends of placed intervals within range
                conflict_until = None
                # Check each minute from start to end-1 efficiently via events
                # Build breakpoints
                points = {start}
                for ps, pe, pf in placed:
                    if ps < end and pe > start:
                        if ps > start:
                            points.add(ps)
                        if pe > start and pe < end:
                            points.add(pe)
                points = sorted(points)
                bad_until = None
                for t in points:
                    if t >= end:
                        break
                    # running set at minute t
                    cnt = 1
                    fl = flow
                    for ps, pe, pf in placed:
                        if ps <= t < pe:
                            cnt += 1
                            fl += pf
                    if cnt > max_zones or fl > max_flow:
                        # find the end of this bad segment: next point where it changes
                        # conservatively move start to the next breakpoint after t
                        bad_until = t
                        break
                if bad_until is None:
                    ok = True
                    break
                # advance start to the next point after the blocking time where
                # a running zone ends
                nxt = None
                for ps, pe, pf in placed:
                    if pe > bad_until and (nxt is None or pe < nxt):
                        nxt = pe
                if nxt is None:
                    break
                start = nxt
            if ok:
                placed.append((start, start + run, flow))
                runs.append({"zone": s["name"], "start": start, "end": start + run})
                day_floor = start
                s["last"] = d
                s["due"] = d + s["interval"]
            else:
                put_off.append(s["name"])

        # Zones that were skipped are watered (counted) on that day
        for idx in skipped_idx:
            s = state[idx]
            s["last"] = d
            s["due"] = d + s["interval"]

        skipped_names = [state[i]["name"] for i in sorted(skipped_idx)]

        result.append({
            "day": d,
            "status": "open",
            "runs": runs,
            "skipped": skipped_names,
            "put_off": put_off,
        })

    return result
