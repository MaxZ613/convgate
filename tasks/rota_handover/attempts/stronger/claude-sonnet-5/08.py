from datetime import datetime, timedelta, date
from collections import deque
import math


def parse_dt(s):
    if 'T' in s:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M")
    return datetime.strptime(s, "%Y-%m-%d")


def solve(data):
    people = data["people"]
    first_day = datetime.strptime(data["first_day"], "%Y-%m-%d")
    hh, mm = data["handover"].split(":")
    handover = timedelta(hours=int(hh), minutes=int(mm))
    first_start = first_day + handover
    turn_days = data["turn_days"]
    turns = data["turns"]
    turn_len = timedelta(days=turn_days)

    days_off = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]

    # days off per person: set of date objects
    days_off_map = {}
    for d in days_off:
        p = d["person"]
        dt = datetime.strptime(d["date"], "%Y-%m-%d").date()
        days_off_map.setdefault(p, set()).add(dt)

    # turn start/end times
    turn_starts = [first_start + i * turn_len for i in range(turns)]
    turn_ends = [s + turn_len for s in turn_starts]

    def is_free(person, turn_idx):
        offs = days_off_map.get(person)
        if not offs:
            return True
        start = turn_starts[turn_idx]
        end = turn_ends[turn_idx]
        # check each date in range [start.date(), end.date()]
        d = start.date()
        end_date = end.date()
        # turn spans from start to end, a day off blocks if any part of turn falls on that date
        # i.e., if the day off date's [00:00,24:00) overlaps [start,end)
        while d <= end_date:
            day_start = datetime.combine(d, datetime.min.time())
            day_end = day_start + timedelta(days=1)
            if day_start < end and day_end > start:
                if d in offs:
                    return True == False  # placeholder, will fix below
            d += timedelta(days=1)
        return True

    # Rewrite is_free properly
    def is_free(person, turn_idx):
        offs = days_off_map.get(person)
        if not offs:
            return True
        start = turn_starts[turn_idx]
        end = turn_ends[turn_idx]
        d = start.date()
        end_date = end.date()
        while d <= end_date:
            day_start = datetime.combine(d, datetime.min.time())
            day_end = day_start + timedelta(days=1)
            if day_start < end and day_end > start:
                if d in offs:
                    return False
            d += timedelta(days=1)
        return True

    # Plan turns
    queue = deque(people)
    assignment = [None] * turns  # person name or None (vacant)
    last_person = None

    for i in range(turns):
        n = len(queue)
        chosen = None
        chosen_idx_in_queue = None
        for attempt in range(n):
            candidate = queue[0]
            queue.rotate(-1)  # move to back temporarily to check next, but we need to track position
            # Actually let's do differently: iterate without rotating destructively until found
            pass
        # Redo with clean approach
        break

    # Clean planning implementation
    queue = deque(people)
    assignment = [None] * turns
    last_person = None

    for i in range(turns):
        n = len(queue)
        found = None
        found_pos = None
        for pos in range(n):
            candidate = queue[pos]
            if candidate == last_person:
                continue
            if is_free(candidate, i):
                found = candidate
                found_pos = pos
                break
        if found is not None:
            assignment[i] = found
            # remove from position found_pos, append to back
            # convert deque to list for removal by position
            qlist = list(queue)
            qlist.pop(found_pos)
            qlist.append(found)
            queue = deque(qlist)
            last_person = found
        else:
            assignment[i] = None
            last_person = None  # turn is vacant, so "previous turn" for next check is vacant (nobody)
            # queue stays as is

    # Apply swaps
    for a, b in swaps:
        ia = a - 1
        ib = b - 1
        pa = assignment[ia]
        pb = assignment[ib]
        # check validity
        valid = True
        if pb is not None:
            if not is_free(pb, ia):
                valid = False
        if pa is not None:
            if not is_free(pa, ib):
                valid = False
        if valid:
            assignment[ia], assignment[ib] = pb, pa

    # Build timeline of (start, end, person) for turns before covers
    # Now apply covers - covers override on top, later covers win where overlapping
    # We'll build a list of base intervals from assignment, then apply covers as overlays.

    base_intervals = []
    for i in range(turns):
        base_intervals.append((turn_starts[i], turn_ends[i], assignment[i]))

    # Parse covers
    cover_list = []
    for c in covers:
        cp = c["person"]
        cs = parse_dt(c["start"])
        ce = parse_dt(c["end"])
        cover_list.append((cs, ce, cp))

    # Build a set of all boundary points from base intervals and covers, within the rota range
    rota_start = turn_starts[0]
    rota_end = turn_ends[-1]

    report_start = parse_dt(report["start"])
    report_end = parse_dt(report["end"])

    # Clip to report range for efficiency, but need correct covers logic within rota.
    # We only care about [report_start, report_end)
    boundaries = set()
    boundaries.add(report_start)
    boundaries.add(report_end)

    for s, e, p in base_intervals:
        if e > report_start and s < report_end:
            boundaries.add(max(s, report_start))
            boundaries.add(min(e, report_end))

    for cs, ce, cp in cover_list:
        if ce > report_start and cs < report_end:
            boundaries.add(max(cs, report_start))
            boundaries.add(min(ce, report_end))

    boundaries = sorted(b for b in boundaries if report_start <= b <= report_end)

    # Build fine-grained segments
    segments = []  # (start, end, person)
    for i in range(len(boundaries) - 1):
        seg_start = boundaries[i]
        seg_end = boundaries[i + 1]
        if seg_start >= seg_end:
            continue
        mid = seg_start  # use seg_start to determine which interval/cover applies (half-open intervals)
        # find base person
        person = None
        for s, e, p in base_intervals:
            if s <= mid < e:
                person = p
                break
        # apply covers in order, later wins
        for cs, ce, cp in cover_list:
            if cs <= mid < ce:
                person = cp
        segments.append((seg_start, seg_end, person))

    # Merge consecutive segments with same person
    merged = []
    for s, e, p in segments:
        if merged and merged[-1][2] == p and merged[-1][1] == s:
            merged[-1] = (merged[-1][0], e, p)
        else:
            merged.append((s, e, p))

    # Compute points
    points = {p: 0.0 for p in people}
    points_int = {p: 0 for p in people}

    def hours_with_weekend(s, e):
        # compute weighted hours: weekend hours count double
        total_hours = 0.0
        cur = s
        while cur < e:
            # go to next day boundary
            day_start = datetime.combine(cur.date(), datetime.min.time())
            next_day = day_start + timedelta(days=1)
            seg_end = min(e, next_day)
            dur = (seg_end - cur).total_seconds() / 3600.0
            weekday = cur.date().weekday()  # Monday=0 ... Saturday=5, Sunday=6
            if weekday in (5, 6):
                total_hours += dur * 2
            else:
                total_hours += dur
            cur = seg_end
        return total_hours

    stretch_points = []
    for s, e, p in merged:
        hrs = hours_with_weekend(s, e)
        pts = math.ceil(hrs - 1e-9)  # round up, careful with float precision
        # Actually need round up properly; use a more precise method avoiding float issues
        stretch_points.append((s, e, p, pts))
        if p is not None:
            points_int[p] += pts

    # Better precision approach: use fractions or round carefully
    # Let's redo with Fraction to avoid float errors
    from fractions import Fraction

    def hours_with_weekend_frac(s, e):
        total = Fraction(0)
        cur = s
        while cur < e:
            day_start = datetime.combine(cur.date(), datetime.min.time())
            next_day = day_start + timedelta(days=1)
            seg_end = min(e, next_day)
            dur_minutes = Fraction((seg_end - cur).total_seconds(), 1) / Fraction(60)
            dur_hours = dur_minutes / Fraction(60)
            weekday = cur.date().weekday()
            if weekday in (5, 6):
                total += dur_hours * 2
            else:
                total += dur_hours
            cur = seg_end
        return total

    points_int = {p: 0 for p in people}
    stretches_out = []
    for s, e, p in merged:
        frac_hours = hours_with_weekend_frac(s, e)
        # ceiling of a Fraction
        num = frac_hours.numerator
        den = frac_hours.denominator
        pts = -(-num // den)  # ceiling division
        stretches_out.append({
            "start": s.strftime("%Y-%m-%dT%H:%M"),
            "end": e.strftime("%Y-%m-%dT%H:%M"),
            "person": p
        })
        if p is not None:
            points_int[p] += pts

    points_list = []
    for idx, p in enumerate(people):
        points_list.append((p, points_int[p], idx))

    points_list.sort(key=lambda x: (-x[1], x[2]))

    points_out = [{"person": p, "points": pts} for p, pts, _ in points_list]

    return {"stretches": stretches_out, "points": points_out}
