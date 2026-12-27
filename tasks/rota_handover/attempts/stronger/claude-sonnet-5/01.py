from datetime import datetime, timedelta
from collections import deque
import math


def solve(data):
    people = data["people"]
    first_day = data["first_day"]
    handover = data["handover"]
    turn_days = data["turn_days"]
    turns_n = data["turns"]
    days_off = data["days_off"]
    swaps = data["swaps"]
    covers = data["covers"]
    report = data["report"]

    def parse_date(s):
        return datetime.strptime(s, "%Y-%m-%d")

    def parse_dt(s):
        return datetime.strptime(s, "%Y-%m-%dT%H:%M")

    fh, fm = handover.split(":")
    fh = int(fh)
    fm = int(fm)
    start0 = parse_date(first_day) + timedelta(hours=fh, minutes=fm)

    turn_len = timedelta(days=turn_days)

    # turn start/end times
    turn_starts = [start0 + i * turn_len for i in range(turns_n)]
    turn_ends = [start0 + (i + 1) * turn_len for i in range(turns_n)]

    # days off: map person -> set of dates (as date objects), but we need to check if turn overlaps day off
    # day off: date d, from 00:00 to 24:00 of that date
    person_days_off = {}
    for d in days_off:
        p = d["person"]
        dt = parse_date(d["date"])
        person_days_off.setdefault(p, []).append(dt)

    def is_free(person, turn_idx):
        if person not in person_days_off:
            return True
        ts = turn_starts[turn_idx]
        te = turn_ends[turn_idx]
        for day_date in person_days_off[person]:
            day_start = day_date
            day_end = day_date + timedelta(days=1)
            # check overlap between [ts, te) and [day_start, day_end)
            if ts < day_end and day_start < te:
                return False
        return True

    # Plan turns
    queue = deque(people)
    assignment = [None] * turns_n  # person or None (vacant)
    last_person_prev_turn = None

    for i in range(turns_n):
        # find person in queue who can take it
        chosen = None
        chosen_pos = None
        n = len(queue)
        qlist = list(queue)
        for idx, p in enumerate(qlist):
            # check free
            if not is_free(p, i):
                continue
            # check turn before not planned for them
            if i > 0 and assignment[i - 1] == p:
                continue
            chosen = p
            chosen_pos = idx
            break
        if chosen is not None:
            assignment[i] = chosen
            # move to back
            qlist.pop(chosen_pos)
            qlist.append(chosen)
            queue = deque(qlist)
        else:
            assignment[i] = None
            # queue stays as is

    # Apply swaps
    for (a, b) in swaps:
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
            assignment[ia] = pb
            assignment[ib] = pa
        # else void, no change

    # Now build timeline of who is on call, turn by turn, before covers
    # We'll build a list of intervals (start, end, person) for turns
    turn_intervals = []
    for i in range(turns_n):
        turn_intervals.append((turn_starts[i], turn_ends[i], assignment[i]))

    # Apply covers: covers may overlap, later in list wins
    # We need to build final timeline considering covers overlaying base turn assignment
    # Approach: collect all boundary points (turn starts/ends, cover starts/ends), clip to report range later
    # Then for each resulting minimal interval, determine person: start with base turn assignment,
    # then apply covers in order, later cover overrides if it covers that interval point.

    cover_list = []
    for c in covers:
        cp = c["person"]
        cs = parse_dt(c["start"])
        ce = parse_dt(c["end"])
        cover_list.append((cs, ce, cp))

    report_start = parse_dt(report["start"])
    report_end = parse_dt(report["end"])

    # Collect boundary points within [report_start, report_end]
    boundaries = set()
    boundaries.add(report_start)
    boundaries.add(report_end)

    for (ts, te, p) in turn_intervals:
        if ts < report_end and te > report_start:
            if report_start <= ts <= report_end:
                boundaries.add(ts)
            if report_start <= te <= report_end:
                boundaries.add(te)
            # also clip
    for (cs, ce, cp) in cover_list:
        if cs < report_end and ce > report_start:
            if report_start <= cs <= report_end:
                boundaries.add(cs)
            if report_start <= ce <= report_end:
                boundaries.add(ce)

    # Also need boundaries clipped to report range even if turn/cover boundary outside range but overlapping
    # Add clipped boundaries for overlapping ones not fully inside
    for (ts, te, p) in turn_intervals:
        if ts < report_end and te > report_start:
            cs_clip = max(ts, report_start)
            ce_clip = min(te, report_end)
            boundaries.add(cs_clip)
            boundaries.add(ce_clip)
    for (cs, ce, cp) in cover_list:
        if cs < report_end and ce > report_start:
            cs_clip = max(cs, report_start)
            ce_clip = min(ce, report_end)
            boundaries.add(cs_clip)
            boundaries.add(ce_clip)

    sorted_boundaries = sorted(b for b in boundaries if report_start <= b <= report_end)

    # Build minimal intervals
    intervals = []
    for i in range(len(sorted_boundaries) - 1):
        s = sorted_boundaries[i]
        e = sorted_boundaries[i + 1]
        if s < e:
            intervals.append((s, e))

    # For each minimal interval, find person: base from turn, then override by covers (later wins)
    final_intervals = []  # (start, end, person)
    for (s, e) in intervals:
        mid = s + (e - s) / 2
        person = None
        # find turn covering mid
        for (ts, te, p) in turn_intervals:
            if ts <= mid < te:
                person = p
                break
        # apply covers in order, later overrides
        for (cs, ce, cp) in cover_list:
            if cs <= mid < ce:
                person = cp
        final_intervals.append((s, e, person))

    # Merge consecutive intervals with same person
    merged = []
    for (s, e, p) in final_intervals:
        if merged and merged[-1][2] == p and merged[-1][1] == s:
            merged[-1] = (merged[-1][0], e, p)
        else:
            merged.append((s, e, p))

    # Build stretches output
    stretches = []
    for (s, e, p) in merged:
        stretches.append({
            "start": s.strftime("%Y-%m-%dT%H:%M"),
            "end": e.strftime("%Y-%m-%dT%H:%M"),
            "person": p
        })

    # Compute points
    points_map = {p: 0 for p in people}

    def compute_points_for_stretch(s, e, person):
        if person is None:
            return
        # split by calendar day to apply weekend doubling
        total_minutes_weighted = 0
        cur = s
        while cur < e:
            day_start = cur.replace(hour=0, minute=0, second=0, microsecond=0)
            next_day = day_start + timedelta(days=1)
            seg_end = min(e, next_day)
            minutes = (seg_end - cur).total_seconds() / 60.0
            weekday = cur.weekday()  # Monday=0 ... Sunday=6
            is_weekend = weekday in (5, 6)
            weight = 2 if is_weekend else 1
            total_minutes_weighted += minutes * weight
            cur = seg_end
        hours = total_minutes_weighted / 60.0
        pts = math.ceil(hours - 1e-9)  # careful rounding
        # Actually just ceil, but floating point issues - use more careful approach
        points_map[person] += int(pts)

    for (s, e, p) in merged:
        if p is not None:
            compute_points_for_stretch(s, e, p)

    # Build points output
    points_list = [{"person": p, "points": points_map[p]} for p in people]
    points_list.sort(key=lambda x: (-x["points"], people.index(x["person"])))

    return {
        "stretches": stretches,
        "points": points_list
    }
