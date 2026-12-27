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

    # Determine day status
    status = {}
    delay_left = 0
    for d in range(1, n_days + 1):
        if d in off:
            status[d] = "off"
            continue
        r = rain[d - 1]
        if r >= rain_limit:
            status[d] = "rain"
            delay_left = rain_delay
            continue
        if delay_left > 0:
            status[d] = "rain"
            delay_left -= 1
            continue
        status[d] = "open"

    # Zone state
    state = []
    for z in zones:
        state.append({
            "name": z["name"],
            "due": z["first_due"],
            "interval": z["interval"],
            "minutes": z["minutes"],
            "flow": z["flow"],
            "covered": z["covered"],
            "last": None,  # day last watered; None = never
        })

    def rain_since(last, day):
        # rain of days after `last` up to and including `day`; if never watered, from day 1
        start = 1 if last is None else last + 1
        total = 0
        for dd in range(start, day + 1):
            total += rain[dd - 1]
        return total

    result = []
    for day in range(1, n_days + 1):
        st = status[day]
        if st != "open":
            result.append({"day": day, "status": st, "runs": [], "skipped": [], "put_off": []})
            continue

        due_zones = []
        for idx, z in enumerate(state):
            if z["due"] <= day:
                due_zones.append((idx, z))

        skipped = []
        candidates = []  # (due_day, -runtime, idx, zone, runtime)
        for idx, z in due_zones:
            base = -(-(percent * z["minutes"]) // 100)  # ceil
            if z["covered"]:
                rt = base
            else:
                rt = base - mpm * rain_since(z["last"], day)
            if rt < min_run:
                skipped.append((idx, z))
            else:
                candidates.append((z["due"], -rt, idx, z, rt))

        candidates.sort(key=lambda c: (c[0], c[1], c[2]))

        placed = []  # (start, end, flow)
        runs = []
        put_off = []
        last_start = open_t

        def fits(start, end, flow):
            # check constraints over time interval [start, end)
            # Evaluate at the start and at each start/end event within the interval
            events = {start}
            for (s, e, f) in placed:
                if s > start and s < end:
                    events.add(s)
                if e > start and e < end:
                    events.add(e)
            for t in events:
                count = 0
                draw = 0
                for (s, e, f) in placed:
                    if s <= t < e:
                        count += 1
                        draw += f
                if count + 1 > max_zones or draw + flow > max_flow:
                    return False
            return True

        for (due_day, neg_rt, idx, z, rt) in candidates:
            start = last_start
            placed_ok = False
            if start + rt <= close_t:
                while start + rt <= close_t:
                    if fits(start, start + rt, z["flow"]):
                        placed_ok = True
                        break
                    start += 1
            if placed_ok:
                end = start + rt
                placed.append((start, end, z["flow"]))
                runs.append({"zone": z["name"], "start": start, "end": end})
                last_start = start
                z["last"] = day
                z["due"] = day + z["interval"]
            else:
                put_off.append(z["name"])

        # Skipped zones count as watered on this day
        skipped_sorted = sorted(skipped, key=lambda p: p[0])
        for idx, z in skipped_sorted:
            z["last"] = day
            z["due"] = day + z["interval"]

        result.append({
            "day": day,
            "status": "open",
            "runs": runs,
            "skipped": [z["name"] for _, z in skipped_sorted],
            "put_off": put_off,
        })

    return result
