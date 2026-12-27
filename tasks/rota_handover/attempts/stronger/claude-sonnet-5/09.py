from datetime import datetime, timedelta, date
import math

def solve(data):
    people = data["people"]
    first_day = data["first_day"]
    handover = data["handover"]
    turn_days = data["turn_days"]
    turns = data["turns"]
    days_off = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]

    fmt_date = "%Y-%m-%d"
    fmt_hm = "%H:%M"
    fmt_dt = "%Y-%m-%dT%H:%M"

    fd = datetime.strptime(first_day, fmt_date)
    h = datetime.strptime(handover, fmt_hm)
    start0 = fd.replace(hour=h.hour, minute=h.minute)

    turn_len = timedelta(days=turn_days)

    # turn boundaries
    turn_starts = [start0 + i * turn_len for i in range(turns)]
    turn_ends = [s + turn_len for s in turn_starts]

    # days off: map person -> set of dates
    days_off_map = {}
    for d in days_off:
        p = d["person"]
        dt = datetime.strptime(d["date"], fmt_date).date()
        days_off_map.setdefault(p, set()).add(dt)

    def is_free(person, t_start, t_end):
        # check if any day off date overlaps [t_start, t_end)
        offs = days_off_map.get(person)
        if not offs:
            return True
        # iterate over dates covered by [t_start, t_end)
        d = t_start.date()
        end_date = t_end.date()
        # the turn might span multiple days; check each date in range
        cur = d
        while True:
            day_start = datetime(cur.year, cur.month, cur.day)
            day_end = day_start + timedelta(days=1)
            # overlap with [t_start, t_end)?
            if day_start < t_end and day_end > t_start:
                if cur in offs:
                    return False
            if day_start >= t_end:
                break
            cur = cur + timedelta(days=1)
            if cur > end_date:
                break
        return True

    # plan turns
    queue = list(people)
    assigned = [None] * turns  # person or None for vacant
    last_person = None

    for i in range(turns):
        t_start = turn_starts[i]
        t_end = turn_ends[i]
        chosen = None
        chosen_idx = -1
        for idx, p in enumerate(queue):
            if p == last_person:
                continue
            if is_free(p, t_start, t_end):
                chosen = p
                chosen_idx = idx
                break
        if chosen is not None:
            assigned[i] = chosen
            # move to back
            queue.pop(chosen_idx)
            queue.append(chosen)
            last_person = chosen
        else:
            assigned[i] = None
            last_person = None

    # apply swaps
    for a, b in swaps:
        ia = a - 1
        ib = b - 1
        pa = assigned[ia]
        pb = assigned[ib]
        # check validity
        # if pa moves to turn b, must be free for turn b (if pa is not None)
        # if pb moves to turn a, must be free for turn a (if pb is not None)
        valid = True
        if pa is not None:
            if not is_free(pa, turn_starts[ib], turn_ends[ib]):
                valid = False
        if pb is not None:
            if not is_free(pb, turn_starts[ia], turn_ends[ia]):
                valid = False
        if valid:
            assigned[ia], assigned[ib] = pb, pa

    # Now build timeline of (start, end, person_or_None) from turns
    # This covers the whole rota from turn_starts[0] to turn_ends[-1]
    segments = []
    for i in range(turns):
        segments.append([turn_starts[i], turn_ends[i], assigned[i]])

    # apply covers: later covers in list override earlier ones and base turns
    # We need to build a final timeline considering covers with overlap handling
    # Approach: collect all boundary points (events) from segments and covers,
    # then for each resulting minimal interval, determine the person by checking
    # which cover (last in list) applies, else which turn segment applies.

    rota_start = turn_starts[0]
    rota_end = turn_ends[-1]

    # Parse covers into datetime ranges
    cover_list = []
    for c in covers:
        cs = datetime.strptime(c["start"], fmt_dt)
        ce = datetime.strptime(c["end"], fmt_dt)
        cover_list.append((cs, ce, c["person"]))

    # collect breakpoints
    points_set = set()
    points_set.add(rota_start)
    points_set.add(rota_end)
    for s, e, p in segments:
        points_set.add(s)
        points_set.add(e)
    for cs, ce, p in cover_list:
        # clip to rota range for breakpoints purposes (but keep actual for logic)
        if cs > rota_start and cs < rota_end:
            points_set.add(cs)
        elif cs <= rota_start:
            points_set.add(rota_start)
        if ce > rota_start and ce < rota_end:
            points_set.add(ce)
        elif ce >= rota_end:
            points_set.add(rota_end)

    # also report boundaries
    rep_start = datetime.strptime(report["start"], fmt_dt)
    rep_end = datetime.strptime(report["end"], fmt_dt)
    points_set.add(rep_start)
    points_set.add(rep_end)

    pts = sorted(p for p in points_set if rota_start <= p <= rota_end)

    def person_at(t):
        # t is a point in time; find which turn segment [s,e) contains t
        base = None
        for s, e, p in segments:
            if s <= t < e:
                base = p
                break
        # apply covers: last one in list that covers t wins
        result = base
        for cs, ce, p in cover_list:
            if cs <= t < ce:
                result = p
        return result

    # build fine segments between consecutive points
    fine_segs = []
    for i in range(len(pts) - 1):
        s = pts[i]
        e = pts[i+1]
        if s >= e:
            continue
        mid = s  # use start point to determine person (half-open interval, constant within)
        p = person_at(s)
        fine_segs.append((s, e, p))

    # merge consecutive fine segs with same person
    merged = []
    for s, e, p in fine_segs:
        if merged and merged[-1][2] == p:
            merged[-1] = (merged[-1][0], e, p)
        else:
            merged.append((s, e, p))

    # clip to report range
    clipped = []
    for s, e, p in merged:
        ns = max(s, rep_start)
        ne = min(e, rep_end)
        if ns < ne:
            clipped.append((ns, ne, p))

    # merge again (in case clipping created adjacency issues - shouldn't but safe)
    final = []
    for s, e, p in clipped:
        if final and final[-1][2] == p and final[-1][1] == s:
            final[-1] = (final[-1][0], e, p)
        else:
            final.append((s, e, p))

    # compute points
    points_map = {p: 0 for p in people}

    def hours_weighted(s, e):
        # compute weighted hours between datetime s and e (s < e), 
        # counting weekend (Sat/Sun by date) double
        total = 0.0
        cur = s
        while cur < e:
            day_end = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end = min(e, day_end)
            dur_hours = (seg_end - cur).total_seconds() / 3600.0
            wd = cur.weekday()  # Monday=0 ... Sunday=6
            if wd in (5, 6):
                total += dur_hours * 2
            else:
                total += dur_hours
            cur = seg_end
        return total

    stretches_out = []
    for s, e, p in final:
        stretches_out.append({
            "start": s.strftime(fmt_dt),
            "end": e.strftime(fmt_dt),
            "person": p
        })
        if p is not None:
            wh = hours_weighted(s, e)
            pts_val = math.ceil(wh - 1e-9)  # round up, guard float issues
            points_map[p] = points_map.get(p, 0) + pts_val

    # order points by descending points, then by people order
    people_index = {p: i for i, p in enumerate(people)}
    points_list = [{"person": p, "points": points_map.get(p, 0)} for p in people]
    points_list.sort(key=lambda x: (-x["points"], people_index[x["person"]]))

    return {
        "stretches": stretches_out,
        "points": points_list
    }
