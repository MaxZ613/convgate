import math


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

    # Determine status of each day
    status = {}
    delay_left = 0
    for d in range(1, n_days + 1):
        if d in off:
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
            "first_due": z["first_due"],
            "interval": z["interval"],
            "minutes": z["minutes"],
            "flow": z["flow"],
            "covered": z["covered"],
            "next_due": z["first_due"],
            "last_watered": None,  # day number of last watering, None if never
            "due_since": None,
        })

    result = []

    def rain_since(last, day):
        # rain of days after `last` up to and including `day`; if last is None, from day 1
        start = 1 if last is None else last + 1
        total = 0
        for d in range(start, day + 1):
            total += rain[d - 1]
        return total

    def fits(placed, start, dur, flow):
        end = start + dur
        # check at every minute in [start, end) the count and flow of overlapping runs
        # Points where usage changes: starts of existing runs within window and start
        points = {start}
        for (s, e, f) in placed:
            if s < end and e > start:
                points.add(max(s, start))
        for t in sorted(points):
            if t >= end:
                continue
            cnt = 1
            fl = flow
            for (s, e, f) in placed:
                if s <= t < e:
                    cnt += 1
                    fl += f
            if cnt > max_zones or fl > max_flow:
                return False
        return True

    for d in range(1, n_days + 1):
        st = status[d]
        if st != "open":
            result.append({"day": d, "status": st, "runs": [], "skipped": [], "put_off": []})
            continue

        # Determine due zones
        due = []
        for idx, z in enumerate(state):
            if z["next_due"] <= d:
                if z["due_since"] is None:
                    z["due_since"] = z["next_due"]
                due.append(idx)

        # compute run times
        info = {}
        skipped_idx = []
        for idx in due:
            z = state[idx]
            base = -(-percent * z["minutes"] // 100)  # ceil
            if not z["covered"]:
                base -= mpm * rain_since(z["last_watered"], d)
            if base < min_run:
                skipped_idx.append(idx)
            else:
                info[idx] = base

        # Skipped zones count as watered on that day
        for idx in skipped_idx:
            z = state[idx]
            z["last_watered"] = d
            z["next_due"] = d + z["interval"]
            z["due_since"] = None

        # Order of placement
        order = sorted(
            info.keys(),
            key=lambda i: (state[i]["due_since"], -info[i], i),
        )

        placed = []  # (start, end, flow)
        runs = []
        put_off = []
        day_floor = open_t
        for idx in order:
            z = state[idx]
            dur = info[idx]
            flow = z["flow"]
            t = day_floor
            found = None
            while True:
                if t + dur > close_t:
                    break
                if fits(placed, t, dur, flow):
                    found = t
                    break
                t += 1
            if found is None:
                put_off.append(z["name"])
                continue
            placed.append((found, found + dur, flow))
            runs.append({"zone": z["name"], "start": found, "end": found + dur})
            day_floor = found
            z["last_watered"] = d
            z["next_due"] = d + z["interval"]
            z["due_since"] = None

        skipped_names = [state[i]["name"] for i in sorted(skipped_idx)]
        result.append({
            "day": d,
            "status": "open",
            "runs": runs,
            "skipped": skipped_names,
            "put_off": put_off,
        })

    return result
