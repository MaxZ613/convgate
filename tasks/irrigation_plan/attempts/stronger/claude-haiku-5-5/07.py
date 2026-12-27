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
        elif delay_left > 0:
            status[d] = "rain"
            delay_left -= 1
        else:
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
            "last_watered": None,  # day of last watering
        })

    def rain_since(last, day):
        # rain of days after `last` up to and including `day`; if last None, from day 1
        start = 1 if last is None else last + 1
        total = 0
        for dd in range(start, day + 1):
            total += rain[dd - 1]
        return total

    results = []
    for day in range(1, n_days + 1):
        st = status[day]
        if st != "open":
            results.append({"day": day, "status": st, "runs": [], "skipped": [], "put_off": []})
            continue

        due_zones = []
        for idx, zs in enumerate(state):
            if zs["due"] <= day:
                # compute run time
                base = -(-percent * zs["minutes"] // 100)  # ceil
                if not zs["covered"]:
                    base -= mpm * rain_since(zs["last_watered"], day)
                due_zones.append((zs["due"], idx, base))

        skipped = []
        to_place = []
        for due_day, idx, rt in due_zones:
            if rt < min_run:
                skipped.append((idx, state[idx]["name"]))
                zs = state[idx]
                zs["last_watered"] = day
                zs["due"] = day + zs["interval"]
            else:
                to_place.append((due_day, -rt, idx, rt))

        to_place.sort(key=lambda t: (t[0], t[1], t[2]))

        # running intervals: list of (start, end, zones_count, flow)
        running = []
        runs = []
        put_off = []
        cur_min = open_t

        def fits(start, end, flow):
            # check constraints over [start, end)
            # sweep over breakpoints
            points = {start}
            for (s, e, _, _) in running:
                if s < end and e > start:
                    if s > start:
                        points.add(s)
                    if e > start and e < end:
                        points.add(e)
            for p in sorted(points):
                if p >= end:
                    continue
                cnt = 1
                fl = flow
                for (s, e, _, f) in running:
                    if s <= p < e:
                        cnt += 1
                        fl += f
                if cnt > max_zones or fl > max_flow:
                    return False
            return True

        for due_day, _, idx, rt in to_place:
            zs = state[idx]
            flow = zs["flow"]
            start = cur_min
            # candidate start times: open_t, and ends of running intervals >= start
            candidates = {start}
            for (s, e, _, _) in running:
                if e >= start:
                    candidates.add(e)
            placed = False
            for cand in sorted(candidates):
                if cand < start:
                    continue
                end = cand + rt
                if end > close_t:
                    break
                if fits(cand, end, flow):
                    running.append((cand, end, 1, flow))
                    runs.append({"zone": zs["name"], "start": cand, "end": end})
                    cur_min = cand
                    zs["last_watered"] = day
                    zs["due"] = day + zs["interval"]
                    placed = True
                    break
            if not placed:
                put_off.append(zs["name"])

        skipped.sort(key=lambda t: t[0])
        results.append({
            "day": day,
            "status": "open",
            "runs": runs,
            "skipped": [nm for _, nm in skipped],
            "put_off": put_off,
        })

    return results
