def solve(data):
    rain = data["rain"]
    off_days = set(data["off_days"])
    rain_limit = data["rain_limit"]
    rain_delay = data["rain_delay"]
    open_t = data["open"]
    close_t = data["close"]
    max_zones = data["max_zones"]
    max_flow = data["max_flow"]
    percent = data["percent"]
    minutes_per_mm = data["minutes_per_mm"]
    min_run = data["min_run"]
    zones = data["zones"]

    n_days = len(rain)

    # determine status of each day (1-indexed)
    # rain day: rain >= rain_limit
    # delay days follow rain days, counted among non-off days
    status = {}  # day -> "open"/"off"/"rain"
    delay_remaining = 0
    for day in range(1, n_days + 1):
        r = rain[day - 1]
        is_off = day in off_days
        is_rain_trigger = r >= rain_limit

        if is_off:
            status[day] = "off"
            # off days don't consume delay, but rain trigger still sets/resets delay
            if is_rain_trigger:
                delay_remaining = rain_delay
            continue

        # not an off day
        if is_rain_trigger:
            status[day] = "rain"
            delay_remaining = rain_delay
        elif delay_remaining > 0:
            status[day] = "rain"
            delay_remaining -= 1
        else:
            status[day] = "open"

    # zone state
    zone_state = []
    for z in zones:
        zone_state.append({
            "name": z["name"],
            "first_due": z["first_due"],
            "interval": z["interval"],
            "minutes": z["minutes"],
            "flow": z["flow"],
            "covered": z["covered"],
            "due_since": z["first_due"],  # day since which it's been due
            "last_watered_day": None,  # day index after which rain counts from
            "next_due": z["first_due"],
        })

    results = []

    for day in range(1, n_days + 1):
        st = status[day]
        if st != "open":
            results.append({
                "day": day,
                "status": st,
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue

        # open day - determine due zones
        due_list = []  # list of zone_state dicts that are due
        for zs in zone_state:
            if zs["next_due"] <= day:
                due_list.append(zs)

        # compute run time for each due zone
        # rain since last watered: sum rain from (last_watered_day+1) to day, or from day 1 to day if never watered
        candidates = []  # (zs, run_time)
        skipped_names = []
        for zs in due_list:
            base = -(-(percent * zs["minutes"]) // 100)  # ceil division
            if not zs["covered"]:
                if zs["last_watered_day"] is None:
                    start_rain_day = 1
                else:
                    start_rain_day = zs["last_watered_day"] + 1
                total_rain = 0
                if start_rain_day <= day:
                    total_rain = sum(rain[start_rain_day - 1: day])
                base -= minutes_per_mm * total_rain
            run_time = base
            if run_time < min_run:
                # skipped
                skipped_names.append(zs["name"])
                # counts as watered
                zs["last_watered_day"] = day
                zs["next_due"] = day + zs["interval"]
            else:
                candidates.append((zs, run_time))

        # order skipped by order of zones list
        name_order = {z["name"]: i for i, z in enumerate(zones)}
        skipped_names.sort(key=lambda nm: name_order[nm])

        # order candidates:
        # 1. due_since earliest first
        # 2. longer run time first
        # 3. order of zones list
        def sort_key(item):
            zs, rt = item
            return (zs["due_since"], -rt, name_order[zs["name"]])

        candidates.sort(key=sort_key)

        # now place them one by one
        runs = []
        put_off = []
        # track intervals: list of (start, end, flow) for placed zones today
        placed = []  # (start, end, flow)

        last_start = open_t  # not before open, not before start of any zone already placed

        for zs, run_time in candidates:
            # find earliest start >= last_start (not before open, not before start of last placed)
            # actually "not before the start of any zone already placed" means >= max of all starts placed so far
            # since we place in order, last_start tracks the max start so far
            earliest = last_start

            # need to find earliest time t >= earliest such that:
            # - t + run_time <= close
            # - during [t, t+run_time), at every moment, concurrent zones <= max_zones
            # - during [t, t+run_time), at every moment, concurrent flow <= max_flow

            # candidate start times: earliest, or any end time of placed zones that is >= earliest
            candidate_times = set()
            candidate_times.add(earliest)
            for (s, e, f) in placed:
                if e >= earliest:
                    candidate_times.add(e)
            candidate_times = sorted(candidate_times)

            found_start = None
            for t in candidate_times:
                if t < earliest:
                    continue
                end_t = t + run_time
                if end_t > close_t:
                    continue
                # check constraints throughout [t, end_t)
                # events: at time t, zones that overlap with [t, end_t)
                # need to check at every sub-interval boundary within [t, end_t)
                # collect boundary points from placed zones that fall within (t, end_t)
                boundaries = set([t])
                for (s, e, f) in placed:
                    if t < s < end_t:
                        boundaries.add(s)
                    if t < e < end_t:
                        boundaries.add(e)
                ok = True
                for bt in boundaries:
                    # count zones active at time bt (i.e., s <= bt < e)
                    cnt = 0
                    flow_sum = 0
                    for (s, e, f) in placed:
                        if s <= bt < e:
                            cnt += 1
                            flow_sum += f
                    # plus this new zone
                    cnt += 1
                    flow_sum += zs["flow"]
                    if cnt > max_zones or flow_sum > max_flow:
                        ok = False
                        break
                if ok:
                    found_start = t
                    break

            if found_start is None:
                # put off
                put_off.append(zs["name"])
                continue

            end_time = found_start + run_time
            placed.append((found_start, end_time, zs["flow"]))
            runs.append({"zone": zs["name"], "start": found_start, "end": end_time})
            last_start = found_start

            # update zone state
            zs["last_watered_day"] = day
            zs["next_due"] = day + zs["interval"]

        results.append({
            "day": day,
            "status": "open",
            "runs": runs,
            "skipped": skipped_names,
            "put_off": put_off
        })

    return results
