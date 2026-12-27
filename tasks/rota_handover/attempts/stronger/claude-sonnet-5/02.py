from datetime import datetime, timedelta, date

def solve(data):
    people = data["people"]
    first_day = datetime.strptime(data["first_day"], "%Y-%m-%d")
    hh, mm = map(int, data["handover"].split(":"))
    first_start = first_day + timedelta(hours=hh, minutes=mm)
    turn_days = data["turn_days"]
    turns_n = data["turns"]
    turn_len = timedelta(days=turn_days)

    days_off = data["days_off"]
    swaps = data["swaps"]
    covers_in = data["covers"]
    report = data["report"]

    # turn boundaries
    turn_start = [first_start + i*turn_len for i in range(turns_n)]
    turn_end = [s + turn_len for s in turn_start]

    # days off: map person -> set of date objects
    off_map = {}
    for d in days_off:
        p = d["person"]
        dt = datetime.strptime(d["date"], "%Y-%m-%d").date()
        off_map.setdefault(p, set()).add(dt)

    def is_free(person, idx):
        # free for turn idx if no part of turn falls on one of their days off
        offs = off_map.get(person)
        if not offs:
            return True
        s = turn_start[idx]
        e = turn_end[idx]
        # iterate dates covered by [s, e)
        d = s.date()
        end_date = (e - timedelta(minutes=1)).date()
        cur = d
        while cur <= end_date:
            if cur in offs:
                return False
            cur += timedelta(days=1)
        return True

    # plan turns
    queue = list(people)
    assigned = [None] * turns_n  # person or None (vacant)
    prev_person = None
    for i in range(turns_n):
        chosen = None
        chosen_pos = None
        for pos, p in enumerate(queue):
            if p == prev_person:
                continue
            if is_free(p, i):
                chosen = p
                chosen_pos = pos
                break
        if chosen is not None:
            assigned[i] = chosen
            queue.pop(chosen_pos)
            queue.append(chosen)
            prev_person = chosen
        else:
            assigned[i] = None
            prev_person = None

    # swaps
    for a, b in swaps:
        ia = a - 1
        ib = b - 1
        pa = assigned[ia]
        pb = assigned[ib]
        # check validity
        valid = True
        if pb is not None:
            if not is_free(pb, ia):
                valid = False
        if pa is not None:
            if not is_free(pa, ib):
                valid = False
        if valid:
            assigned[ia], assigned[ib] = pb, pa

    # Build timeline of (start, end, person) for turns
    # Then apply covers as overlays, later covers win
    # We'll build a list of events (time points) and determine owner at each interval

    # parse covers
    covers = []
    for c in covers_in:
        s = datetime.strptime(c["start"], "%Y-%m-%dT%H:%M")
        e = datetime.strptime(c["end"], "%Y-%m-%dT%H:%M")
        covers.append((s, e, c["person"]))

    report_start = datetime.strptime(report["start"], "%Y-%m-%dT%H:%M")
    report_end = datetime.strptime(report["end"], "%Y-%m-%dT%H:%M")

    # collect all boundary points within report range
    points_set = set()
    points_set.add(report_start)
    points_set.add(report_end)

    for i in range(turns_n):
        s, e = turn_start[i], turn_end[i]
        if s < report_end and e > report_start:
            points_set.add(max(s, report_start))
            points_set.add(min(e, report_end))

    for (s, e, p) in covers:
        if s < report_end and e > report_start:
            points_set.add(max(s, report_start))
            points_set.add(min(e, report_end))

    pts = sorted(points_set)
    # filter to within [report_start, report_end]
    pts = [p for p in pts if report_start <= p <= report_end]
    pts = sorted(set(pts))

    # for each interval [pts[k], pts[k+1]) determine owner
    def owner_at(mid):
        # find turn containing mid
        owner = None
        # find which turn interval mid falls into
        # linear search ok given turns <=60
        for i in range(turns_n):
            if turn_start[i] <= mid < turn_end[i]:
                owner = assigned[i]
                break
        # apply covers in order, later wins
        for (s, e, p) in covers:
            if s <= mid < e:
                owner = p
        return owner

    intervals = []
    for k in range(len(pts)-1):
        s = pts[k]
        e = pts[k+1]
        if s >= e:
            continue
        mid = s + (e - s)/2
        owner = owner_at(mid)
        intervals.append((s, e, owner))

    # merge consecutive intervals with same owner
    stretches = []
    for s, e, owner in intervals:
        if stretches and stretches[-1][2] == owner and stretches[-1][1] == s:
            stretches[-1] = (stretches[-1][0], e, owner)
        else:
            stretches.append((s, e, owner))

    # compute points
    points = {p: 0 for p in people}

    def hours_weighted(s, e):
        # compute total weighted hours between s and e, weekend counts double
        total = 0.0
        cur = s
        while cur < e:
            # process in day-sized chunks aligned to midnight
            day_start = datetime(cur.year, cur.month, cur.day)
            next_midnight = day_start + timedelta(days=1)
            chunk_end = min(e, next_midnight)
            dur_hours = (chunk_end - cur).total_seconds() / 3600.0
            wd = cur.date().weekday()  # Monday=0 ... Sunday=6
            mult = 2 if wd >= 5 else 1
            total += dur_hours * mult
            cur = chunk_end
        return total

    import math
    out_stretches = []
    for s, e, owner in stretches:
        out_stretches.append({
            "start": s.strftime("%Y-%m-%dT%H:%M"),
            "end": e.strftime("%Y-%m-%dT%H:%M"),
            "person": owner
        })
        if owner is not None:
            w = hours_weighted(s, e)
            pts_val = math.ceil(w - 1e-9)
            points[owner] += pts_val

    points_list = []
    for p in people:
        points_list.append({"person": p, "points": points[p]})

    points_list.sort(key=lambda x: (-x["points"], people.index(x["person"])))

    return {"stretches": out_stretches, "points": points_list}
