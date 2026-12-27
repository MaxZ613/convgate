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
    # process in order, keep track of remaining delay days
    status = [None] * (n_days + 1)  # 1-indexed
    remaining_delay = 0
    for day in range(1, n_days + 1):
        r = rain[day - 1]
        is_off = day in off_days
        is_rain_day = r >= rain_limit

        if is_off:
            status[day] = "off"
            # off days don't count toward delay countdown, but a rain day on an off day still
            # resets the delay (since "A day with rain_limit mm or more is a rain day, whether or not it is an off day")
            if is_rain_day:
                remaining_delay = rain_delay
            # off days do not count among the delay days that follow, so don't decrement remaining_delay
            continue

        # not an off day
        if is_rain_day:
            status[day] = "rain"
            remaining_delay = rain_delay
        else:
            if remaining_delay > 0:
                status[day] = "rain"
                remaining_delay -= 1
            else:
                status[day] = "open"

    # zone state
    # due_since: the day since which zone has been due (starts as first_due)
    # last_watered: day on which zone was last actually run (for rain calc); None if never
    due_since = {}
    last_watered_day = {}  # for rain-since calculation; None means from day 1
    next_due = {}
    for z in zones:
        name = z["name"]
        due_since[name] = z["first_due"]
        last_watered_day[name] = None

    zone_by_name = {z["name"]: z for z in zones}
    zone_index = {z["name"]: i for i, z in enumerate(zones)}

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

        # open day: find due zones
        due_zones = [name for name in due_since if due_since[name] <= day]

        # compute run time for each due zone
        # rain since last watered (exclusive of that day) up to and including current day
        candidates = []  # (name, run_time)
        skipped = []
        for name in due_zones:
            z = zone_by_name[name]
            base = -(-(percent * z["minutes"]) // 100)  # ceil division
            if not z["covered"]:
                lw = last_watered_day[name]
                if lw is None:
                    start_day = 1
                else:
                    start_day = lw + 1
                rain_sum = sum(rain[d - 1] for d in range(start_day, day + 1) if start_day <= day)
                base -= minutes_per_mm * rain_sum
            if base < min_run:
                # skip
                skipped.append(name)
                # counts as watered
                due_since[name] = day + z["interval"]
                last_watered_day[name] = day
            else:
                candidates.append((name, base))

        # order skipped by order of zones list
        skipped.sort(key=lambda nm: zone_index[nm])

        # order candidates: by due_since ascending, then run_time descending, then zones order
        # need due_since value at time of sorting - but due_since might have been updated for skipped ones only
        def sort_key(item):
            name, rt = item
            return (due_since[name], -rt, zone_index[name])

        candidates.sort(key=sort_key)

        runs = []
        put_off = []

        # track running zones: list of (start, end, flow) placed so far
        placed = []  # (start, end, flow)

        for name, run_time in candidates:
            z = zone_by_name[name]
            flow = z["flow"]

            # find earliest start time >= open_t, >= last placed start (not before start of any zone already placed that day)
            # "not before the start of any zone already placed on that day" - meaning >= max start of placed
            min_start = open_t
            if placed:
                min_start = max(min_start, placed[-1][0])

            # we need to find earliest minute t >= min_start such that for all time in [t, t+run_time)
            # the constraints hold, considering existing placed zones' intervals

            # candidate start times: min_start, and end times of placed zones that are >= min_start
            candidate_starts = set()
            candidate_starts.add(min_start)
            for (s, e, f) in placed:
                if e >= min_start:
                    candidate_starts.add(e)
                if s >= min_start:
                    candidate_starts.add(s)

            candidate_starts = sorted(candidate_starts)

            found_start = None
            for t in candidate_starts:
                if t < min_start:
                    continue
                end_t = t + run_time
                if end_t > close_t:
                    continue
                # check constraints over [t, end_t)
                # at no time during run more than max_zones running (including this one)
                # at no time during run flow exceeds max_flow (including this one)
                # check against all placed zones
                ok = True
                # build list of time points to check: start/end points of placed zones within [t, end_t)
                check_points = set([t])
                for (s, e, f) in placed:
                    if t <= s < end_t:
                        check_points.add(s)
                    if t <= e < end_t:
                        check_points.add(e)
                for cp in check_points:
                    count = 1  # this zone
                    flow_sum = flow
                    for (s, e, f) in placed:
                        if s <= cp < e:
                            count += 1
                            flow_sum += f
                    if count > max_zones or flow_sum > max_flow:
                        ok = False
                        break
                if ok:
                    found_start = t
                    break

            if found_start is None:
                put_off.append(name)
                continue

            end_time = found_start + run_time
            placed.append((found_start, end_time, flow))
            runs.append({"zone": name, "start": found_start, "end": end_time})
            due_since[name] = day + z["interval"]
            last_watered_day[name] = day

        result.append({
            "day": day,
            "status": "open",
            "runs": runs,
            "skipped": skipped,
            "put_off": put_off
        })

    return result
