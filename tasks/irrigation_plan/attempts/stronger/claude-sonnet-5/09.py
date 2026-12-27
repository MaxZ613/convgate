import math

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

    # determine day status
    statuses = [None] * (n_days + 1)  # 1-indexed
    delay_remaining = 0
    for day in range(1, n_days + 1):
        r = rain[day - 1]
        is_rain_day = r >= rain_limit
        if day in off_days:
            statuses[day] = "off"
            # off days don't count against delay, but rain day detection still happens
            if is_rain_day:
                delay_remaining = rain_delay
            continue
        if is_rain_day:
            statuses[day] = "rain"
            delay_remaining = rain_delay
            continue
        if delay_remaining > 0:
            statuses[day] = "rain"
            delay_remaining -= 1
            continue
        statuses[day] = "open"

    # zone state
    # due_since: the day since the zone has been due (first_due initially)
    # next_due: when next due
    zone_state = {}
    for z in zones:
        zone_state[z["name"]] = {
            "due_since": z["first_due"],
            "last_watered_day": None,  # day index after which rain starts counting; None means count from day 1
        }

    results = []

    for day in range(1, n_days + 1):
        status = statuses[day]
        if status != "open":
            results.append({
                "day": day,
                "status": status,
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue

        # find due zones
        due_zones = []
        for z in zones:
            name = z["name"]
            st = zone_state[name]
            if st["due_since"] <= day:
                due_zones.append(z)

        # compute run time for each due zone
        candidates = []  # (zone, run_time, due_since)
        skipped_names = []
        for z in due_zones:
            name = z["name"]
            st = zone_state[name]
            base = math.ceil(percent * z["minutes"] / 100)
            if not z["covered"]:
                if st["last_watered_day"] is None:
                    start_rain_day = 1
                else:
                    start_rain_day = st["last_watered_day"] + 1
                total_rain = 0
                for d in range(start_rain_day, day + 1):
                    if 1 <= d <= n_days:
                        total_rain += rain[d - 1]
                base -= minutes_per_mm * total_rain
            run_time = base
            if run_time < min_run:
                # skipped, counts as watered
                skipped_names.append(name)
                st["last_watered_day"] = day
                st["due_since"] = day + z["interval"]
            else:
                candidates.append((z, run_time, st["due_since"]))

        # order skipped_names by order in zones list
        zone_order = {z["name"]: i for i, z in enumerate(zones)}
        skipped_names.sort(key=lambda nm: zone_order[nm])

        # order candidates: due_since asc, run_time desc, zones order asc
        candidates.sort(key=lambda c: (c[2], -c[1], zone_order[c[0]["name"]]))

        # place zones
        runs = []  # list of dicts with zone, start, end, flow
        put_off_names = []

        def can_place(start, run_time, flow, current_runs):
            end = start + run_time
            if end > close_t:
                return False
            # check constraints at every relevant time point
            # events: start/end times of current runs within [start, end)
            # we need max_zones and max_flow constraints at all times during [start, end)
            # check at this zone's start, and at all other zones' start/end that fall within [start,end)
            times_to_check = set()
            times_to_check.add(start)
            for r in current_runs:
                if start <= r["start"] < end:
                    times_to_check.add(r["start"])
                if start < r["end"] <= end:
                    times_to_check.add(r["end"])
            for t in times_to_check:
                if t == end:
                    continue
                count = 1  # this zone counts since during [start,end) it's running at any t in that interval except end
                flow_sum = flow
                for r in current_runs:
                    if r["start"] <= t < r["end"]:
                        count += 1
                        flow_sum += r["flow"]
                if count > max_zones or flow_sum > max_flow:
                    return False
            return True

        for z, run_time, due_since in candidates:
            name = z["name"]
            flow = z["flow"]
            # earliest start: not before open, not before start of any zone already placed on that day
            min_start = open_t
            for r in runs:
                if r["start"] > min_start:
                    min_start = r["start"]
            # actually "not before the start of any zone already placed" means start >= max start of placed zones
            # find candidate start times: open_t, and all end times of existing runs that are >= min_start
            candidate_starts = set()
            candidate_starts.add(min_start)
            for r in runs:
                if r["end"] >= min_start:
                    candidate_starts.add(r["end"])
            candidate_starts = sorted(candidate_starts)

            placed = False
            for cs in candidate_starts:
                if cs < min_start:
                    continue
                if can_place(cs, run_time, flow, runs):
                    runs.append({"zone": name, "start": cs, "end": cs + run_time, "flow": flow})
                    st = zone_state[name]
                    st["last_watered_day"] = day
                    st["due_since"] = day + z["interval"]
                    placed = True
                    break
            if not placed:
                put_off_names.append(name)

        results.append({
            "day": day,
            "status": "open",
            "runs": [{"zone": r["zone"], "start": r["start"], "end": r["end"]} for r in runs],
            "skipped": skipped_names,
            "put_off": put_off_names
        })

    return results
