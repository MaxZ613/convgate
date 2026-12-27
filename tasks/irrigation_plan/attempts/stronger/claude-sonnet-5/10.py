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
    zones_cfg = data["zones"]

    n_days = len(rain)

    # Determine status for each day (1-indexed)
    status = {}  # day -> "off" / "rain" / "open"
    delay_remaining = 0
    for day in range(1, n_days + 1):
        r = rain[day - 1]
        is_off = day in off_days
        is_rain_trigger = r >= rain_limit

        if is_off:
            status[day] = "off"
            # delay doesn't count down on off days, but if rain trigger happens, reset delay
            if is_rain_trigger:
                delay_remaining = rain_delay
            continue

        # not an off day
        if is_rain_trigger:
            status[day] = "rain"
            delay_remaining = rain_delay
            continue

        if delay_remaining > 0:
            status[day] = "rain"
            delay_remaining -= 1
            continue

        status[day] = "open"

    # zone state
    # due_since: the day since which zone has been due (starts at first_due)
    # last_watered: day on which zone was last watered (None if never)
    zone_state = {}
    for z in zones_cfg:
        zone_state[z["name"]] = {
            "due_since": z["first_due"],
            "last_watered": None,
            "cfg": z
        }

    result = []

    for day in range(1, n_days + 1):
        st = status[day]
        if st != "open":
            result.append({
                "day": day,
                "status": st,
                "runs": [],
                "skipped": [],
                "put_off": []
            })
            continue

        # find due zones
        due_zones = []
        for z in zones_cfg:
            name = z["name"]
            zs = zone_state[name]
            if zs["due_since"] <= day:
                due_zones.append(z)

        # compute run time for each due zone
        candidates = []  # list of dicts with info
        skipped_names_in_order = []  # order of zones list
        skipped_set = set()

        zone_run_info = {}  # name -> (run_time, due_since)

        for z in zones_cfg:
            name = z["name"]
            zs = zone_state[name]
            if zs["due_since"] > day:
                continue
            base = math.ceil(z["minutes"] * percent / 100)
            if not z["covered"]:
                last_w = zs["last_watered"]
                if last_w is None:
                    start_day = 1
                else:
                    start_day = last_w + 1
                total_rain = 0
                if start_day <= day:
                    for d in range(start_day, day + 1):
                        total_rain += rain[d - 1]
                base -= minutes_per_mm * total_rain
            if base < min_run:
                # skipped - counts as watered
                zs["last_watered"] = day
                zs["due_since"] = day + z["interval"]
                skipped_set.add(name)
            else:
                zone_run_info[name] = (base, zs["due_since"])

        # build skipped list in order of zones config
        skipped_list = [z["name"] for z in zones_cfg if z["name"] in skipped_set]

        # order due (not skipped) zones
        due_list = []
        for idx, z in enumerate(zones_cfg):
            name = z["name"]
            if name in zone_run_info:
                run_time, due_since = zone_run_info[name]
                due_list.append((due_since, -run_time, idx, z, run_time))

        due_list.sort(key=lambda x: (x[0], x[1], x[2]))

        # scheduling
        # track intervals of (start,end,flow) for placed zones
        placed_runs = []  # list of dicts: start, end, flow
        runs_output = []
        put_off_list = []

        def can_place(start, end, flow):
            # check max_zones and max_flow at every point during [start, end)
            # build list of time points to check: start times of existing runs and our start,
            # that fall within [start, end)
            # Since runs are intervals, check at each run's start point within [start,end)
            # plus our own start
            points = set()
            points.add(start)
            for r in placed_runs:
                if start <= r["start"] < end:
                    points.add(r["start"])
            for p in points:
                count = 1  # this zone
                flow_sum = flow
                for r in placed_runs:
                    if r["start"] <= p < r["end"]:
                        count += 1
                        flow_sum += r["flow"]
                if count > max_zones or flow_sum > max_flow:
                    return False
            return True

        for due_since, neg_run_time, idx, z, run_time in due_list:
            name = z["name"]
            flow = z["flow"]

            # earliest start: not before open_t, not before start of any zone already placed today
            min_start = open_t
            for r in placed_runs:
                if r["start"] > min_start:
                    min_start = max(min_start, r["start"])
            # Actually "not before the start of any zone already placed on that day"
            # means start >= every placed zone's start, so min_start = max(open_t, max placed start)
            if placed_runs:
                max_placed_start = max(r["start"] for r in placed_runs)
                min_start = max(open_t, max_placed_start)
            else:
                min_start = open_t

            # candidate times: try min_start, and end times of overlapping runs as potential next slots
            # We need earliest minute >= min_start such that it works for whole duration run_time
            # Candidate start times: min_start, and all end times of placed_runs that are >= min_start
            candidate_times = set()
            candidate_times.add(min_start)
            for r in placed_runs:
                if r["end"] >= min_start:
                    candidate_times.add(r["end"])
            candidate_times = sorted(candidate_times)

            chosen_start = None
            for cand in candidate_times:
                end = cand + run_time
                if end > close_t:
                    continue
                if can_place(cand, end, flow):
                    chosen_start = cand
                    break

            if chosen_start is None:
                # put off
                put_off_list.append(name)
                continue

            end = chosen_start + run_time
            placed_runs.append({"start": chosen_start, "end": end, "flow": flow, "name": name})
            runs_output.append({"zone": name, "start": chosen_start, "end": end})

            # update zone state - watered today
            zone_state[name]["last_watered"] = day
            zone_state[name]["due_since"] = day + z["interval"]

        result.append({
            "day": day,
            "status": "open",
            "runs": runs_output,
            "skipped": skipped_list,
            "put_off": put_off_list
        })

    return result
