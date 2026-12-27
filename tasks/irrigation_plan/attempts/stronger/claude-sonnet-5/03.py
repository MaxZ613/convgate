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

    def rain_on(day):
        # day is 1-indexed
        return rain[day - 1]

    # determine status for each day
    statuses = [None] * (n_days + 1)  # 1-indexed
    delay_remaining = 0
    for day in range(1, n_days + 1):
        is_off = day in off_days
        is_rain_day = rain_on(day) >= rain_limit

        if is_off:
            statuses[day] = "off"
            # off days don't count toward delay, but check if it's a rain day to reset/extend delay
            if is_rain_day:
                delay_remaining = rain_delay
            # delay_remaining stays the same otherwise (not decremented since off days don't count)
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

    # zone state tracking
    class ZoneState:
        def __init__(self, cfg, idx):
            self.name = cfg["name"]
            self.first_due = cfg["first_due"]
            self.interval = cfg["interval"]
            self.minutes = cfg["minutes"]
            self.flow = cfg["flow"]
            self.covered = cfg["covered"]
            self.idx = idx
            self.due_since = cfg["first_due"]  # day since which it's due
            self.last_watered_day = None  # day on which last watered (for rain calc)
            self.next_due = cfg["first_due"]

    zone_states = [ZoneState(cfg, i) for i, cfg in enumerate(zones_cfg)]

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
        due_zones = [z for z in zone_states if z.next_due <= day]

        # compute run times
        candidates = []  # (zone, run_time)
        skipped_names = []
        skipped_order = []  # keep original zones order for skipped list

        zone_run_time = {}
        zone_skip = {}

        for z in due_zones:
            base = math.ceil(percent * z.minutes / 100)
            if not z.covered:
                if z.last_watered_day is None:
                    rain_sum = sum(rain[0:day])  # days 1..day, index 0..day-1
                else:
                    # rain of all days after last_watered_day up to and including current day
                    start_idx = z.last_watered_day  # day after last_watered_day is last_watered_day+1, index = last_watered_day
                    rain_sum = sum(rain[start_idx:day])
                run_time = base - minutes_per_mm * rain_sum
            else:
                run_time = base

            if run_time < min_run:
                zone_skip[z.idx] = True
            else:
                zone_run_time[z.idx] = run_time

        # build skipped list in order of zones (original order)
        skipped_list = [z.name for z in zone_states if z.idx in zone_skip]

        # skipped zones count as watered today
        for z in zone_states:
            if z.idx in zone_skip:
                z.last_watered_day = day
                z.next_due = day + z.interval

        # order due & not skipped zones
        not_skipped = [z for z in due_zones if z.idx in zone_run_time]

        def sort_key(z):
            return (z.due_since, -zone_run_time[z.idx], z.idx)

        not_skipped.sort(key=sort_key)

        # placement
        runs = []
        put_off_list = []

        # track running intervals: list of (start, end, flow) for placed zones today
        placed = []  # (start, end, flow)

        last_start = open_t  # earliest minute not before open and not before start of any zone already placed

        for z in not_skipped:
            run_time = zone_run_time[z.idx]
            flow = z.flow

            # find earliest start >= last_start (and >= open_t) satisfying constraints
            # candidate start times: open_t, last_start, and end times of currently placed zones
            # we need earliest minute t >= last_start such that for all time in [t, t+run_time)
            # count of zones running + 1 <= max_zones, and flow sum + this flow <= max_flow

            candidates_times = set()
            candidates_times.add(last_start)
            for (s, e, f) in placed:
                if e >= last_start:
                    candidates_times.add(e)
                if s >= last_start:
                    candidates_times.add(s)

            candidates_times = sorted(candidates_times)

            found_start = None
            for t in candidates_times:
                end_t = t + run_time
                if end_t > close_t:
                    continue
                # check constraints over [t, end_t)
                # check all placed zones overlapping this interval
                ok = True
                # check max_zones and max_flow at all critical points: t, and starts/ends of placed zones within [t, end_t)
                check_points = set()
                check_points.add(t)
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
                # put off
                put_off_list.append(z.name)
                continue

            end_t = found_start + run_time
            runs.append({"zone": z.name, "start": found_start, "end": end_t})
            placed.append((found_start, end_t, flow))
            last_start = found_start

            # update zone state - watered
            z.last_watered_day = day
            z.next_due = day + z.interval

        results.append({
            "day": day,
            "status": "open",
            "runs": runs,
            "skipped": skipped_list,
            "put_off": put_off_list
        })

    return results
