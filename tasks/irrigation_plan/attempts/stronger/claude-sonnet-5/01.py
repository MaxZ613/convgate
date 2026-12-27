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
    zones_in = data["zones"]

    n_days = len(rain)

    def rain_of(day):
        return rain[day-1]

    # Determine status for each day, handling the rain delay chain.
    status = [None]*(n_days+1)  # 1-indexed
    remaining_delay = 0
    for day in range(1, n_days+1):
        is_off = day in off_days
        is_rain_day = rain_of(day) >= rain_limit

        if is_off:
            status[day] = "off"
            # off days don't count against remaining_delay, but if a rain day occurs it still sets
            if is_rain_day:
                remaining_delay = rain_delay
            continue

        if is_rain_day:
            status[day] = "rain"
            remaining_delay = rain_delay
            continue

        if remaining_delay > 0:
            status[day] = "rain"
            remaining_delay -= 1
            continue

        status[day] = "open"

    # zone state
    # due_since: the day since zone has been due (first_due initially)
    # last_watered: day last watered (None if never)
    due_since = {}
    last_watered = {}
    next_due = {}
    for z in zones_in:
        name = z["name"]
        due_since[name] = z["first_due"]
        last_watered[name] = None
        next_due[name] = z["first_due"]

    zone_by_name = {z["name"]: z for z in zones_in}
    order_index = {z["name"]: i for i, z in enumerate(zones_in)}

    results = []

    for day in range(1, n_days+1):
        st = status[day]
        runs = []
        skipped = []
        put_off = []

        if st != "open":
            results.append({
                "day": day, "status": st, "runs": [], "skipped": [], "put_off": []
            })
            continue

        # find due zones: next_due[name] <= day
        due_list = []
        for z in zones_in:
            name = z["name"]
            if next_due[name] <= day:
                due_list.append(name)

        # compute run time for each due zone
        candidates = []  # (name, run_time)
        for name in due_list:
            z = zone_by_name[name]
            base = math.ceil(percent * z["minutes"] / 100)
            if not z["covered"]:
                # rain since last watered up to and including today
                if last_watered[name] is None:
                    start_day = 1
                else:
                    start_day = last_watered[name] + 1
                total_rain = sum(rain[d-1] for d in range(start_day, day+1)) if start_day <= day else 0
                run_time = base - minutes_per_mm * total_rain
            else:
                run_time = base

            if run_time < min_run:
                # skipped - counts as watered
                skipped.append(name)
                last_watered[name] = day
                next_due[name] = day + z["interval"]
                due_since.pop(name, None)
            else:
                candidates.append((name, run_time))

        # order skipped by order of zones
        skipped.sort(key=lambda n: order_index[n])

        # order candidates: by due_since asc, then run_time desc, then order of zones
        def due_since_of(name):
            z = zone_by_name[name]
            # due_since is the day the zone became due; we tracked due_since dict but need accurate value
            return due_since[name]

        candidates.sort(key=lambda t: (due_since_of(t[0]), -t[1], order_index[t[0]]))

        # Now place zones one by one
        placed_runs = []  # list of dicts with zone,start,end,flow
        current_day_start = open_t

        for name, run_time in candidates:
            z = zone_by_name[name]
            flow = z["flow"]

            # earliest start >= open_t and >= start of last placed zone (not end, start!)
            min_start = open_t
            if placed_runs:
                min_start = max(min_start, placed_runs[-1]["start"])

            # find earliest time >= min_start such that for the whole [t, t+run_time)
            # concurrency and flow constraints hold with already placed runs
            # We need to search candidate times: min_start, and end times of placed runs that are > min_start
            candidate_times = set()
            candidate_times.add(min_start)
            for r in placed_runs:
                if r["end"] > min_start:
                    candidate_times.add(r["end"])
            candidate_times = sorted(t for t in candidate_times if t >= min_start)

            chosen_start = None
            for t in candidate_times:
                end_t = t + run_time
                if end_t > close_t:
                    continue
                # check constraints over interval [t, end_t)
                # at every moment, count active zones (including this one) and flow
                # Need to check at this candidate start: count zones active at time t (from placed_runs)
                # that are running at t, i.e. r.start <= t < r.end
                # Since run_time doesn't change over interval unless another zone starts/stops,
                # the only change points are starts/ends of other zones. We need to check all time points
                # within [t, end_t) where events occur, plus t itself.
                check_points = [t]
                for r in placed_runs:
                    if t < r["start"] < end_t:
                        check_points.append(r["start"])
                    if t < r["end"] < end_t:
                        check_points.append(r["end"])
                ok = True
                for cp in check_points:
                    active = [r for r in placed_runs if r["start"] <= cp < r["end"]]
                    count = len(active) + 1
                    total_flow = sum(r["flow"] for r in active) + flow
                    if count > max_zones or total_flow > max_flow:
                        ok = False
                        break
                if ok:
                    chosen_start = t
                    break

            if chosen_start is None:
                # put off
                put_off.append(name)
                continue

            end_time = chosen_start + run_time
            placed_runs.append({"zone": name, "start": chosen_start, "end": end_time, "flow": flow})
            # update state
            last_watered[name] = day
            next_due[name] = day + z["interval"]
            due_since.pop(name, None)

        # for zones not due today, due_since stays same; for due but put off, due_since remains (still due)
        # Build runs output in order placed
        runs = [{"zone": r["zone"], "start": r["start"], "end": r["end"]} for r in placed_runs]

        results.append({
            "day": day,
            "status": "open",
            "runs": runs,
            "skipped": skipped,
            "put_off": put_off
        })

    return results
