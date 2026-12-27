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
        else:
            status[d] = None
    # rain days and delays
    delay_left = 0
    for d in range(1, n_days + 1):
        if d in off:
            continue
        if rain[d - 1] >= rain_limit:
            delay_left = rain_delay
            status[d] = "rain"
            continue
        if delay_left > 0:
            delay_left -= 1
            status[d] = "rain"
        else:
            status[d] = "open"

    # Prefix sums of rain for "rain since last watering" queries
    # rain_between(a, b) = sum of rain for days a..b inclusive (1-indexed)
    prefix = [0] * (n_days + 1)
    for d in range(1, n_days + 1):
        prefix[d] = prefix[d - 1] + rain[d - 1]

    def rain_sum(a, b):
        if a > b:
            return 0
        a = max(a, 1)
        b = min(b, n_days)
        if a > b:
            return 0
        return prefix[b] - prefix[a - 1]

    # State per zone
    state = []
    for z in zones:
        state.append({
            "name": z["name"],
            "due": z["first_due"],  # next due day
            "last": None,           # day last watered
            "interval": z["interval"],
            "minutes": z["minutes"],
            "flow": z["flow"],
            "covered": z["covered"],
            "idx": len(state),
        })

    result = []

    for d in range(1, n_days + 1):
        day_entry = {"day": d, "status": status[d], "runs": [], "skipped": [], "put_off": []}
        if status[d] != "open":
            result.append(day_entry)
            continue

        # Determine due zones and run times
        due = []
        for zs in state:
            if zs["due"] <= d:
                base = (percent * zs["minutes"] + 99) // 100
                if zs["covered"]:
                    rt = base
                else:
                    start_rain_day = 1 if zs["last"] is None else zs["last"] + 1
                    rt = base - mpm * rain_sum(start_rain_day, d)
                due.append((zs, rt))

        # Split skipped
        to_place = []
        skipped_set = set()
        for zs, rt in due:
            if rt < min_run:
                skipped_set.add(zs["name"])
            else:
                to_place.append((zs, rt))

        # Mark skipped as watered today
        for zs, rt in due:
            if zs["name"] in skipped_set:
                zs["last"] = d
                zs["due"] = d + zs["interval"]
        day_entry["skipped"] = [z["name"] for z in zones if z["name"] in skipped_set]

        # Order
        to_place.sort(key=lambda t: (t[0]["due"], -t[1], t[0]["idx"]))

        # Placement
        placed = []  # list of (start, end, flow)
        day_start = open_t
        put_off = []
        for zs, rt in to_place:
            start = day_start
            while True:
                end = start + rt
                if end > close_t:
                    start = None
                    break
                # check constraints over [start, end)
                # candidate feasible if at every minute t in [start,end) running count < max_zones and flow sum + f <= max_flow
                # Check using event points: relevant change points are starts and ends of placed runs within window
                ok = True
                points = {start}
                for (ps, pe, pf) in placed:
                    if ps < end and pe > start:
                        points.add(max(ps, start))
                for t in sorted(points):
                    if t >= end:
                        continue
                    cnt = 0
                    fl = 0
                    for (ps, pe, pf) in placed:
                        if ps <= t < pe:
                            cnt += 1
                            fl += pf
                    if cnt + 1 > max_zones or fl + zs["flow"] > max_flow:
                        ok = False
                        break
                if ok:
                    break
                # advance start to next end point after start that is > start
                nxt = None
                for (ps, pe, pf) in placed:
                    if pe > start and (nxt is None or pe < nxt):
                        if pe > start:
                            nxt = pe if nxt is None else min(nxt, pe)
                if nxt is None:
                    start = None
                    break
                start = nxt
            if start is None:
                put_off.append(zs["name"])
                continue
            end = start + rt
            placed.append((start, end, zs["flow"]))
            day_entry["runs"].append({"zone": zs["name"], "start": start, "end": end})
            day_start = start
            zs["last"] = d
            zs["due"] = d + zs["interval"]

        day_entry["put_off"] = put_off
        result.append(day_entry)

    return result
