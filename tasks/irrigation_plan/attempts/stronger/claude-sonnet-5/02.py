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
        is_off = day in off_days
        is_rain_limit_day = r >= rain_limit

        if is_off:
            statuses[day] = "off"
            # off days don't count against delay, but rain day status still applies
            if is_rain_limit_day:
                delay_remaining = rain_delay
            # delay_remaining stays as is if not reduced (off days don't count)
            continue

        # not an off day
        if is_rain_limit_day:
            statuses[day] = "rain"
            delay_remaining = rain_delay
        elif delay_remaining > 0:
            statuses[day] = "rain"
            delay_remaining -= 1
        else:
            statuses[day] = "open"

    # zone state
    # due_since: the day since zone has been due (starts as first_due)
    # last_watered_day: None initially
    due_since = {}
    last_watered_day = {}
    next_due = {}
    for z in zones:
        name = z["name"]
        due_since[name] = z["first_due"]
        last_watered_day[name] = None
        next_due[name] = z["first_due"]

    zone_index = {z["name"]: i for i, z in enumerate(zones)}
    zone_by_name = {z["name"]: z for z in zones}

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

        # open day: find due zones
        due_zones = []
        for z in zones:
            name = z["name"]
            if next_due[name] <= day:
                due_zones.append(z)

        # compute run time for each due zone
        # rain since last watered (exclusive) up to and including current day
        zone_info = []  # list of (name, run_time, due_since_day, original_index)
        skipped = []
        for z in zones:
            name = z["name"]
            if next_due[name] > day:
                continue
            base_minutes = math.ceil(percent * z["minutes"] / 100)
            if not z["covered"]:
                lw = last_watered_day[name]
                if lw is None:
                    rain_sum = sum(rain[0:day])  # days 1..day, index 0..day-1
                else:
                    # rain of all days after lw, up to and including day
                    rain_sum = sum(rain[lw:day])  # index lw corresponds to day lw+1
                run_time = base_minutes - minutes_per_mm * rain_sum
            else:
                run_time = base_minutes

            if run_time < min_run:
                skipped.append(name)
                # counts as watered
                last_watered_day[name] = day
                next_due[name] = day + z["interval"]
            else:
                zone_info.append((name, run_time, due_since[name], zone_index[name]))

        # sort skipped by order of zones (original order)
        skipped_sorted = sorted(skipped, key=lambda n: zone_index[n])

        # order due zones not skipped
        # 1. earliest due_since first
        # 2. longer run time first
        # 3. order of zones
        zone_info.sort(key=lambda t: (t[2], -t[1], t[3]))

        # place zones
        placed_runs = []  # list of dicts with zone, start, end, flow
        put_off = []

        # track for each minute, number running and flow - but we need interval-based checking
        # We'll keep a list of (start, end, flow) for placed zones on this day
        placed_intervals = []  # (start, end, flow)

        last_start = open_t  # earliest minute not before open and not before start of any zone already placed

        for name, run_time, dsince, zidx in zone_info:
            z = zone_by_name[name]
            flow = z["flow"]

            # find earliest start time >= last_start (not before start of any zone already placed means
            # start >= max start so far, i.e., >= last_start)
            start_candidate = last_start

            # we need earliest minute t >= start_candidate such that:
            # for all time in [t, t+run_time), count of zones running (including this) <= max_zones
            # and flow sum <= max_flow
            # and t+run_time <= close_t

            # Build list of event points: candidate times are start_candidate, or end times of placed intervals
            # that are >= start_candidate
            candidates = set()
            candidates.add(start_candidate)
            for (s, e, f) in placed_intervals:
                if e >= start_candidate:
                    candidates.add(e)
            candidates = sorted(candidates)

            found_start = None
            for t in candidates:
                if t < start_candidate:
                    continue
                end_t = t + run_time
                if end_t > close_t:
                    continue
                # check constraints over [t, end_t)
                # count overlapping intervals
                ok = True
                # check at every "event" point within [t, end_t) - need max over the interval
                # collect breakpoints
                points = set([t])
                for (s, e, f) in placed_intervals:
                    if t < e and s < end_t:
                        if s > t:
                            points.add(s)
                        if e > t and e < end_t:
                            points.add(e)
                points = sorted(p for p in points if t <= p < end_t)
                for p in points:
                    count = 1  # this zone itself
                    flow_sum = flow
                    for (s, e, f) in placed_intervals:
                        if s <= p < e:
                            count += 1
                            flow_sum += f
                    if count > max_zones or flow_sum > max_flow:
                        ok = False
                        break
                if ok:
                    found_start = t
                    break

            if found_start is None:
                # try also times beyond candidates - but actually since constraints only change at
                # event points, if none of the candidate starts work, no later time before close works either
                # in a feasible way with smaller count... Actually we should also consider times after last end
                # Let's also check: what if no candidate found but there's room after all placed intervals end?
                # The candidates already include all relevant breakpoints and start_candidate.
                # If still none works try the maximum end time (fully clear)
                end_times = [e for (s,e,f) in placed_intervals]
                if end_times:
                    t = max(max(end_times), start_candidate)
                else:
                    t = start_candidate
                end_t = t + run_time
                if end_t <= close_t:
                    found_start = t
                else:
                    found_start = None

            if found_start is None:
                put_off.append(name)
                continue
            else:
                end_t = found_start + run_time
                placed_runs.append({"zone": name, "start": found_start, "end": end_t})
                placed_intervals.append((found_start, end_t, flow))
                last_start = found_start
                last_watered_day[name] = day
                next_due[name] = day + z["interval"]

        results.append({
            "day": day,
            "status": "open",
            "runs": placed_runs,
            "skipped": skipped_sorted,
            "put_off": put_off
        })

    return results
