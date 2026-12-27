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

    # determine day statuses
    # rain day: rain[day] >= rain_limit
    # delay mechanism: when a rain day occurs, it sets a delay counter
    # the stop covers the next rain_delay days that are not off days
    # if another rain day comes during delay, its own delay restarts from that day

    statuses = [None] * (n_days + 1)  # 1-indexed

    remaining_delay = 0  # number of non-off days still to be blocked after a rain day
    for day in range(1, n_days + 1):
        r = rain[day - 1]
        is_off = day in off_days
        is_rain_day = r >= rain_limit

        if is_off:
            statuses[day] = "off"
            # off days don't count toward delay, and don't consume delay
            # but if this day is also a rain day, does it set delay? 
            # off days status is "off" regardless of rain day or not
            # but a rain day's delay should still be set even if off day itself
            if is_rain_day:
                remaining_delay = rain_delay
            continue

        # day is not off
        if is_rain_day:
            statuses[day] = "rain"
            remaining_delay = rain_delay
        else:
            if remaining_delay > 0:
                statuses[day] = "rain"
                remaining_delay -= 1
            else:
                statuses[day] = "open"

    # Now simulate zone watering
    # track for each zone: next_due day, last_watered day (or None meaning use day1)
    zone_state = {}
    for z in zones:
        zone_state[z["name"]] = {
            "due_since": z["first_due"],
            "last_watered": None,  # day on which last watered, or None
        }

    zone_by_name = {z["name"]: z for z in zones}
    zone_order_index = {z["name"]: i for i, z in enumerate(zones)}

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
            state = zone_state[name]
            if state["due_since"] <= day:
                due_zones.append(z)

        # compute run time for each due zone
        # rain since last watered (exclusive of watering day) up to and including current day
        # if never watered: rain from day 1 to current day inclusive
        candidates = []  # (zone, run_time, due_since)
        skipped_names = []
        for z in due_zones:
            name = z["name"]
            state = zone_state[name]
            base = math.ceil(percent * z["minutes"] / 100)
            if not z["covered"]:
                if state["last_watered"] is None:
                    start_rain_day = 1
                else:
                    start_rain_day = state["last_watered"] + 1
                total_rain = sum(rain[d-1] for d in range(start_rain_day, day + 1) if d <= n_days)
                run_time = base - minutes_per_mm * total_rain
            else:
                run_time = base

            if run_time < min_run:
                # skipped
                skipped_names.append(name)
                # counts as watered
                state["last_watered"] = day
                state["due_since"] = day + z["interval"]
            else:
                candidates.append((z, run_time, state["due_since"]))

        # sort skipped by order of zones
        skipped_names_sorted = [z["name"] for z in zones if z["name"] in skipped_names]

        # order candidates: due_since ascending, run_time descending, then zones order
        candidates.sort(key=lambda c: (c[2], -c[1], zone_order_index[c[0]["name"]]))

        runs = []
        put_off = []

        # track running intervals: list of (start, end, flow) for zones placed (that actually ran)
        placed_runs = []  # (start, end, flow)

        last_start = open_t  # not before open, not before start of any zone already placed that day
        # Actually "not before the start of any zone already placed on that day" - meaning track the max start so far
        # We need earliest minute meeting constraints, searching from max(open, last_placed_start)

        current_min_start = open_t

        for z, run_time, due_since in candidates:
            name = z["name"]
            flow = z["flow"]

            # find earliest start >= current_min_start such that:
            # - start + run_time <= close
            # - at no time during [start, start+run_time) do more than max_zones run (including this)
            # - at no time during [start, start+run_time) does flow exceed max_flow (including this)

            # Generate candidate start times: current_min_start, and end times of placed runs that are >= current_min_start
            candidate_starts = set()
            candidate_starts.add(current_min_start)
            for (s, e, f) in placed_runs:
                if e >= current_min_start:
                    candidate_starts.add(e)

            candidate_starts = sorted(candidate_starts)

            found_start = None
            for cs in candidate_starts:
                if cs < current_min_start:
                    continue
                end = cs + run_time
                if end > close_t:
                    continue
                # check constraints over interval [cs, end)
                # count zones running simultaneously at any point, and flow
                # check against all placed_runs
                # find all time points to check: cs, and starts/ends of overlapping placed runs within [cs,end)
                check_points = set()
                check_points.add(cs)
                for (s, e, f) in placed_runs:
                    if s < end and e > cs:
                        if s > cs:
                            check_points.add(s)
                        if e > cs and e < end:
                            check_points.add(e)
                ok = True
                for t in check_points:
                    if t < cs or t >= end:
                        continue
                    count = 1  # this zone
                    total_flow = flow
                    for (s, e, f) in placed_runs:
                        if s <= t < e:
                            count += 1
                            total_flow += f
                    if count > max_zones or total_flow > max_flow:
                        ok = False
                        break
                if ok:
                    found_start = cs
                    break

            if found_start is None:
                # put off
                put_off.append(name)
                continue

            end = found_start + run_time
            placed_runs.append((found_start, end, flow))
            runs.append({"zone": name, "start": found_start, "end": end})
            current_min_start = found_start

            # update zone state
            zone_state[name]["last_watered"] = day
            zone_state[name]["due_since"] = day + z["interval"]

        results.append({
            "day": day,
            "status": "open",
            "runs": runs,
            "skipped": skipped_names_sorted,
            "put_off": put_off
        })

    return results
