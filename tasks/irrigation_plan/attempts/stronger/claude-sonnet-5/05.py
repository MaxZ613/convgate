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
            # off days don't count against delay, but rain day status still independent
            if is_rain_limit_day:
                # a rain day even if off; but off takes priority in status display
                delay_remaining = rain_delay
            # off days not counted among delay days, so don't decrement delay here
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
    zone_state = {}
    for z in zones:
        zone_state[z["name"]] = {
            "due_since": z["first_due"],
            "last_watered_day": None,  # day on which it was last watered (or skipped)
        }

    # prefix sum of rain for range queries
    # rain_prefix[i] = sum of rain[1..i] (1-indexed), rain_prefix[0] = 0
    rain_prefix = [0] * (n_days + 1)
    for i in range(1, n_days + 1):
        rain_prefix[i] = rain_prefix[i - 1] + rain[i - 1]

    def rain_since(last_day, current_day):
        # rain of all days after last_day up to and including current_day
        # if last_day is None, rain from day 1 to current_day
        if last_day is None:
            start = 1
        else:
            start = last_day + 1
        if start > current_day:
            return 0
        return rain_prefix[current_day] - rain_prefix[start - 1]

    results = []

    zone_index = {z["name"]: i for i, z in enumerate(zones)}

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
        skipped = []
        candidates = []  # (due_since, run_time, zone_index, zone)
        for z in due_zones:
            name = z["name"]
            st = zone_state[name]
            base = math.ceil(z["minutes"] * percent / 100)
            if not z["covered"]:
                r = rain_since(st["last_watered_day"], day)
                base -= minutes_per_mm * r
            if base < min_run:
                # skip
                skipped.append(name)
                st["due_since"] = day + z["interval"]
                st["last_watered_day"] = day
            else:
                candidates.append((st["due_since"], base, zone_index[name], z))

        # sort skipped by order of zones list
        skipped_sorted = sorted(skipped, key=lambda nm: zone_index[nm])

        # sort candidates: due_since asc, run_time desc, zones order asc
        candidates.sort(key=lambda c: (c[0], -c[1], c[2]))

        # now place zones
        runs = []  # list of dicts with zone, start, end
        put_off = []

        # track running intervals: list of (start, end, flow) for placed zones (only those that ran)
        placed = []  # (start, end, flow)

        day_start_time = None  # not needed separately, open_t is the floor

        for due_since, run_time, zidx, z in candidates:
            name = z["name"]
            flow = z["flow"]

            # earliest start >= open_t, and >= start of any zone already placed on that day (today)
            # "not before the start of any zone already placed on that day" - meaning overall today's zones
            min_start = open_t
            if placed:
                last_start = max(p[0] for p in placed)
                if last_start > min_start:
                    min_start = last_start

            # find earliest start time >= min_start such that constraints hold for entire run_time duration
            start = find_earliest_start(min_start, run_time, placed, max_zones, max_flow, flow, close_t)

            if start is None:
                # put off
                put_off.append(name)
                # due_since stays same (it stays due)
                continue

            end = start + run_time
            if end > close_t:
                put_off.append(name)
                continue

            placed.append((start, end, flow))
            runs.append({"zone": name, "start": start, "end": end})

            st = zone_state[name]
            st["due_since"] = day + z["interval"]
            st["last_watered_day"] = day

        results.append({
            "day": day,
            "status": "open",
            "runs": runs,
            "skipped": skipped_sorted,
            "put_off": put_off
        })

    return results


def find_earliest_start(min_start, run_time, placed, max_zones, max_flow, flow, close_t):
    # We need to find earliest start >= min_start such that during [start, start+run_time)
    # at no time more than max_zones running (including this), and flow sum <= max_flow (including this)
    # placed is list of (start, end, flow) for already placed zones today

    # candidate start times: min_start, and end times of placed zones that are >= min_start
    candidates = set()
    candidates.add(min_start)
    for (s, e, f) in placed:
        if e >= min_start:
            candidates.add(e)
        if s >= min_start:
            candidates.add(s)

    candidates = sorted(candidates)

    for cand in candidates:
        if cand + run_time > close_t:
            # even this won't work, but maybe a later one won't either; still check all candidates
            continue
        if check_fits(cand, run_time, placed, max_zones, max_flow, flow):
            return cand

    return None


def check_fits(start, run_time, placed, max_zones, max_flow, flow):
    end = start + run_time
    # build list of time points to check: start points within [start, end) from placed zones, plus start itself
    # at any time t in [start, end), count zones active (including this one) must be <= max_zones
    # and flow sum <= max_flow

    # collect critical time points
    points = {start}
    for (s, e, f) in placed:
        if start <= s < end:
            points.add(s)
        if start <= e < end:
            points.add(e)

    for t in points:
        count = 1  # this zone
        fsum = flow
        for (s, e, f) in placed:
            if s <= t < e:
                count += 1
                fsum += f
        if count > max_zones or fsum > max_flow:
            return False

    return True
