import math


def solve(data):
    rain = data["rain"]
    n_days = len(rain)
    off_set = set(data["off_days"])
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

    # Determine status per day
    status = {}
    rain_day = {}
    delay_left = 0
    for d in range(1, n_days + 1):
        if d in off_set:
            status[d] = "off"
            continue
        if rain[d - 1] >= rain_limit:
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
            "last": None,  # day last watered; None if never
        })

    def rain_since(last, day):
        # rain of days after `last` up to and including `day`; if last None, from day 1
        start = 1 if last is None else last + 1
        total = 0
        for dd in range(start, day + 1):
            total += rain[dd - 1]
        return total

    result = []
    for d in range(1, n_days + 1):
        st = status[d]
        if st != "open":
            result.append({"day": d, "status": st, "runs": [], "skipped": [], "put_off": []})
            continue

        # Determine due zones (due <= d and not yet watered today)
        due_list = []
        for idx, z in enumerate(state):
            if z["due"] <= d:
                base = math.ceil(percent * z["minutes"] / 100)
                if not z["covered"]:
                    run = base - mpm * rain_since(z["last"], d)
                else:
                    run = base
                due_list.append((z["due"], idx, run))

        # Classify: skipped if run < min_run
        skipped = []
        candidates = []
        for due_day, idx, run in due_list:
            if run < min_run:
                skipped.append(state[idx]["name"])
                state[idx]["last"] = d
                state[idx]["due"] = d + state[idx]["interval"]
            else:
                candidates.append((due_day, idx, run))

        # Order: earliest due day, then longer run, then zones order
        candidates.sort(key=lambda t: (t[0], -t[2], t[1]))

        runs = []
        put_off = []
        # Placed intervals: (start, end, flow)
        placed = []
        last_start = open_t

        for due_day, idx, run in candidates:
            z = state[idx]
            flow = z["flow"]
            # Find earliest start
            s = max(open_t, last_start)
            found = None
            while True:
                e = s + run
                if e > close_t:
                    break
                # Check constraints over [s, e): concurrent count and flow at every minute.
                # Concurrency changes only at interval starts/ends; check minutes s and
                # each start point of overlapping placed intervals within [s, e).
                check_points = {s}
                for ps, pe, pf in placed:
                    if ps > s and ps < e:
                        check_points.add(ps)
                ok = True
                for t in check_points:
                    cnt = 1
                    fl = flow
                    for ps, pe, pf in placed:
                        if ps <= t < pe:
                            cnt += 1
                            fl += pf
                    if cnt > max_zones or fl > max_flow:
                        ok = False
                        break
                if ok:
                    found = s
                    break
                # Advance s to the next candidate: next end time of a placed interval > s
                nxt = None
                for ps, pe, pf in placed:
                    if pe > s and (nxt is None or pe < nxt):
                        nxt = pe
                if nxt is None:
                    break
                s = nxt
            if found is None:
                put_off.append(z["name"])
                continue
            e = found + run
            placed.append((found, e, flow))
            runs.append({"zone": z["name"], "start": found, "end": e})
            last_start = found
            z["last"] = d
            z["due"] = d + z["interval"]

        result.append({"day": d, "status": "open", "runs": runs,
                       "skipped": [s_ for s_ in [zz["name"] for zz in state] if s_ in set(skipped)],
                       "put_off": put_off})

    return result
