import math


def solve(data):
    rain = data["rain"]
    days = len(rain)
    off_set = set(data["off_days"])
    rain_limit = data["rain_limit"]
    rain_delay = data["rain_delay"]
    opn = data["open"]
    close = data["close"]
    max_zones = data["max_zones"]
    max_flow = data["max_flow"]
    percent = data["percent"]
    minutes_per_mm = data["minutes_per_mm"]
    min_run = data["min_run"]
    zones = data["zones"]

    # Determine day status
    status = {}
    delay_left = 0
    for d in range(1, days + 1):
        if d in off_set:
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

    state = []
    for z in zones:
        state.append({
            "name": z["name"],
            "due": z["first_due"],
            "interval": z["interval"],
            "minutes": z["minutes"],
            "flow": z["flow"],
            "covered": z["covered"],
            "last": None,  # day last watered
            "since_due": None,
        })
    zone_index = {z["name"]: i for i, z in enumerate(zones)}

    def rain_since(last, d):
        # rain from day after `last` up to and including d; if last None, from day 1
        start = 1 if last is None else last + 1
        total = 0
        for k in range(start, d + 1):
            total += rain[k - 1]
        return total

    result = []
    for d in range(1, days + 1):
        st = status[d]
        if st != "open":
            result.append({"day": d, "status": st, "runs": [], "skipped": [], "put_off": []})
            continue

        # Due zones (due day <= d and not yet watered on/after due)
        due_list = []
        for i, s in enumerate(state):
            if s["due"] <= d:
                due_list.append(i)

        # compute run times
        info = {}
        for i in due_list:
            s = state[i]
            base = math.ceil(percent * s["minutes"] / 100)
            if not s["covered"]:
                rm = rain_since(s["last"], d)
                run = base - minutes_per_mm * rm
            else:
                run = base
            info[i] = run

        skipped_idx = []
        to_place = []
        for i in due_list:
            if info[i] < min_run:
                skipped_idx.append(i)
            else:
                to_place.append(i)

        # ordering
        to_place.sort(key=lambda i: (state[i]["due"], -info[i], i))

        # skipped count as watered today
        for i in skipped_idx:
            state[i]["last"] = d
            state[i]["due"] = d + state[i]["interval"]

        placed_runs = []  # (start, end, flow, name)
        runs_out = []
        put_off = []
        day_floor = opn

        for i in to_place:
            s = state[i]
            run = info[i]
            # find earliest start
            start = day_floor
            ok_start = None
            while True:
                end = start + run
                if end > close:
                    break
                # check constraints over [start, end)
                # events: check at each minute from start to end-1 the set of overlapping runs
                conflict_until = None
                # collect overlapping runs
                overlapping = [(a, b, f) for (a, b, f) in placed_runs if a < end and start < b]
                # check each minute in [start, end) — piecewise; use candidate points
                points = {start}
                for a, b, f in overlapping:
                    if a > start:
                        points.add(a)
                    if b < end and b > start:
                        points.add(b)
                bad = False
                for t in sorted(points):
                    active = [(a, b, f) for (a, b, f) in overlapping if a <= t < b]
                    cnt = len(active) + 1
                    flow_sum = sum(f for (_, _, f) in active) + s["flow"]
                    if cnt > max_zones or flow_sum > max_flow:
                        bad = True
                        # find next time when some active run ends
                        nxt = None
                        for a, b, f in active:
                            if nxt is None or b < nxt:
                                nxt = b
                        conflict_until = nxt
                        break
                if not bad:
                    ok_start = start
                    break
                if conflict_until is None or conflict_until <= start:
                    start += 1
                else:
                    start = conflict_until
            if ok_start is None:
                put_off.append(s["name"])
                continue
            st_t = ok_start
            en_t = ok_start + run
            placed_runs.append((st_t, en_t, s["flow"]))
            runs_out.append({"zone": s["name"], "start": st_t, "end": en_t})
            day_floor = st_t
            s["last"] = d
            s["due"] = d + s["interval"]

        skipped_names = [state[i]["name"] for i in sorted(skipped_idx, key=lambda i: i)]
        result.append({
            "day": d,
            "status": "open",
            "runs": runs_out,
            "skipped": skipped_names,
            "put_off": put_off,
        })

    return result
