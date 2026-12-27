from datetime import datetime, timedelta
from collections import deque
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
    fmt_time = "%H:%M"
    fmt_dt = "%Y-%m-%dT%H:%M"

    def parse_date(s):
        return datetime.strptime(s, fmt_date)

    def parse_time(s):
        h, m = s.split(":")
        return int(h), int(m)

    def parse_dt(s):
        return datetime.strptime(s, fmt_dt)

    fd = parse_date(first_day)
    hh, hm = parse_time(handover)
    first_start = fd + timedelta(hours=hh, minutes=hm)

    turn_len = timedelta(days=turn_days)

    # turn start/end times
    turn_start = [None] * (turns + 1)  # 1-indexed
    turn_end = [None] * (turns + 1)
    for i in range(1, turns + 1):
        turn_start[i] = first_start + (i - 1) * turn_len
        turn_end[i] = turn_start[i] + turn_len

    # days off: map person -> set of dates (as datetime objects at midnight)
    days_off_map = {}
    for d in days_off:
        p = d["person"]
        dt = parse_date(d["date"])
        days_off_map.setdefault(p, set()).add(dt)

    def is_free(person, start, end):
        # check if any day off date for person overlaps [start, end)
        offs = days_off_map.get(person)
        if not offs:
            return True
        # day off d lasts from d 00:00 to d+1 00:00
        # turn is [start, end)
        # iterate over dates touched by [start,end)
        cur = datetime(start.year, start.month, start.day)
        while cur < end:
            if cur in offs:
                return False
            cur += timedelta(days=1)
        return True

    # Plan turns
    queue = deque(people)
    assigned = [None] * (turns + 1)  # 1-indexed, None = vacant
    last_person = None  # person who had previous turn

    for i in range(1, turns + 1):
        s = turn_start[i]
        e = turn_end[i]
        n = len(queue)
        chosen = None
        chosen_idx = None
        for idx in range(n):
            p = queue[idx]
            if p == last_person:
                continue
            if is_free(p, s, e):
                chosen = p
                chosen_idx = idx
                break
        if chosen is not None:
            # remove from queue at chosen_idx, append to back
            # rotate queue to remove at index
            for _ in range(chosen_idx):
                queue.append(queue.popleft())
            queue.popleft()  # remove chosen
            queue.append(chosen)
            assigned[i] = chosen
            last_person = chosen
        else:
            assigned[i] = None
            last_person = None  # turn before this one for next iteration is this vacant turn

    # Apply swaps
    for (a, b) in swaps:
        pa = assigned[a]
        pb = assigned[b]
        # check validity
        # if pa moves to turn b, need pa free for turn b (if pa is not None)
        # if pb moves to turn a, need pb free for turn a (if pb is not None)
        valid = True
        if pa is not None:
            if not is_free(pa, turn_start[b], turn_end[b]):
                valid = False
        if pb is not None:
            if not is_free(pb, turn_start[a], turn_end[a]):
                valid = False
        if valid:
            assigned[a] = pb
            assigned[b] = pa

    # Build timeline of who's on call per turn (before covers)
    # Now apply covers - build a list of intervals with person, sourced from turns, then overlay covers in order
    # We'll construct a list of (start, end, person) events sorted by time, then apply covers on top

    # Base segments: one per turn
    base_segments = []
    for i in range(1, turns + 1):
        base_segments.append((turn_start[i], turn_end[i], assigned[i]))

    # Parse covers
    cover_list = []
    for c in covers:
        p = c["person"]
        cs = parse_dt(c["start"])
        ce = parse_dt(c["end"])
        cover_list.append((cs, ce, p))

    # Build a sorted list of all boundary points to create fine-grained segments
    boundaries = set()
    rota_start = turn_start[1]
    rota_end = turn_end[turns]
    boundaries.add(rota_start)
    boundaries.add(rota_end)
    for (s, e, p) in base_segments:
        boundaries.add(s)
        boundaries.add(e)
    for (s, e, p) in cover_list:
        # clip to rota range for boundary purposes (but keep actual for determining coverage)
        if s > rota_start and s < rota_end:
            boundaries.add(s)
        if e > rota_start and e < rota_end:
            boundaries.add(e)

    boundaries = sorted(b for b in boundaries if rota_start <= b <= rota_end)

    # For each fine segment [boundaries[i], boundaries[i+1]), determine person
    fine_segments = []
    for i in range(len(boundaries) - 1):
        s = boundaries[i]
        e = boundaries[i + 1]
        if s >= e:
            continue
        # find base person: find which base segment contains s
        mid = s  # use start point since segments are half-open and consistent
        base_person = None
        for (bs, be, bp) in base_segments:
            if bs <= mid < be:
                base_person = bp
                break
        # apply covers in order, later wins
        cur_person = base_person
        for (cs, ce, cp) in cover_list:
            if cs <= mid < ce:
                cur_person = cp
        fine_segments.append((s, e, cur_person))

    # Merge consecutive fine segments with same person
    merged = []
    for (s, e, p) in fine_segments:
        if merged and merged[-1][2] == p and merged[-1][1] == s:
            merged[-1] = (merged[-1][0], e, p)
        else:
            merged.append((s, e, p))

    # Clip to report range
    rs = parse_dt(report["start"])
    re_ = parse_dt(report["end"])

    clipped = []
    for (s, e, p) in merged:
        cs = max(s, rs)
        ce = min(e, re_)
        if cs < ce:
            clipped.append((cs, ce, p))

    # Merge again (just in case, should already be merged but boundaries might create adjacent same-person after clipping)
    final_stretches = []
    for (s, e, p) in clipped:
        if final_stretches and final_stretches[-1][2] == p and final_stretches[-1][1] == s:
            final_stretches[-1] = (final_stretches[-1][0], e, p)
        else:
            final_stretches.append((s, e, p))

    # Compute points
    points = {p: 0 for p in people}

    def hours_with_weekend_double(s, e):
        # compute total "points hours" for period [s,e) with weekend dates counted double
        total = 0.0
        cur = s
        while cur < e:
            # next day boundary
            next_day = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end = min(e, next_day)
            dur_hours = (seg_end - cur).total_seconds() / 3600.0
            # weekday of cur's date
            wd = cur.weekday()  # Monday=0 ... Sunday=6
            mult = 2 if wd >= 5 else 1
            total += dur_hours * mult
            cur = seg_end
        return total

    for (s, e, p) in final_stretches:
        if p is None:
            continue
        h = hours_with_weekend_double(s, e)
        pts = math.ceil(h - 1e-9)  # round up, careful with float precision
        # better: use exact rational arithmetic to avoid float issues
        points[p] = points.get(p, 0) + pts

    # Recompute points more precisely using fractions to avoid floating point errors
    from fractions import Fraction

    def hours_with_weekend_double_frac(s, e):
        total = Fraction(0)
        cur = s
        while cur < e:
            next_day = datetime(cur.year, cur.month, cur.day) + timedelta(days=1)
            seg_end = min(e, next_day)
            dur_seconds = (seg_end - cur).total_seconds()
            dur_hours = Fraction(int(round(dur_seconds)), 3600)
            wd = cur.weekday()
            mult = 2 if wd >= 5 else 1
            total += dur_hours * mult
            cur = seg_end
        return total

    points = {p: 0 for p in people}
    for (s, e, p) in final_stretches:
        if p is None:
            continue
        h = hours_with_weekend_double_frac(s, e)
        # ceiling of fraction
        num = h.numerator
        den = h.denominator
        pts = -(-num // den)  # ceiling division
        points[p] = points.get(p, 0) + pts

    # Build output
    stretches_out = []
    for (s, e, p) in final_stretches:
        stretches_out.append({
            "start": s.strftime(fmt_dt),
            "end": e.strftime(fmt_dt),
            "person": p
        })

    # points sorted by points desc, then by order in people
    person_index = {p: i for i, p in enumerate(people)}
    points_list = [{"person": p, "points": points[p]} for p in people]
    points_list.sort(key=lambda x: (-x["points"], person_index[x["person"]]))

    return {"stretches": stretches_out, "points": points_list}
