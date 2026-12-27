from datetime import datetime, timedelta, date
from collections import deque
import math


def parse_dt(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M")


def parse_date(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def parse_time(s):
    h, m = s.split(":")
    return int(h), int(m)


def solve(data):
    people = data["people"]
    first_day = parse_date(data["first_day"])
    hh, mm = parse_time(data["handover"])
    turn_days = data["turn_days"]
    turns = data["turns"]
    days_off = data.get("days_off", [])
    swaps = data.get("swaps", [])
    covers = data.get("covers", [])
    report = data["report"]

    first_start = datetime(first_day.year, first_day.month, first_day.day, hh, mm)
    turn_len = timedelta(days=turn_days)

    # turn start/end times
    turn_times = []
    for i in range(turns):
        start = first_start + i * turn_len
        end = start + turn_len
        turn_times.append((start, end))

    # days off lookup: person -> set of dates
    days_off_map = {}
    for d in days_off:
        p = d["person"]
        dt = parse_date(d["date"])
        days_off_map.setdefault(p, set()).add(dt)

    def is_free(person, start, end):
        # check if any day off date overlaps [start, end)
        offs = days_off_map.get(person)
        if not offs:
            return True
        # iterate over dates touched by [start, end)
        d = start.date()
        while True:
            day_start = datetime(d.year, d.month, d.day, 0, 0)
            day_end = day_start + timedelta(days=1)
            # check overlap between [day_start, day_end) and [start, end)
            if day_start < end and start < day_end:
                if d in offs:
                    return False
            if day_end >= end:
                break
            d = d + timedelta(days=1)
        return True

    # plan turns
    assignment = [None] * turns  # person or None for vacant
    queue = deque(people)
    prev_person = None

    for i in range(turns):
        start, end = turn_times[i]
        # find first person in queue who is free and not prev_person
        n = len(queue)
        chosen = None
        chosen_idx = None
        for idx in range(n):
            cand = queue[idx]
            if cand == prev_person:
                continue
            if is_free(cand, start, end):
                chosen = cand
                chosen_idx = idx
                break
        if chosen is not None:
            # remove from queue at chosen_idx, append to back
            # rotate queue to remove at index
            temp = list(queue)
            temp.pop(chosen_idx)
            temp.append(chosen)
            queue = deque(temp)
            assignment[i] = chosen
            prev_person = chosen
        else:
            assignment[i] = None
            prev_person = None  # turn is vacant, so "previous turn was not planned for them" - vacant counts as nobody

    # apply swaps
    for s in swaps:
        a, b = s[0] - 1, s[1] - 1
        pa = assignment[a]
        pb = assignment[b]
        start_a, end_a = turn_times[a]
        start_b, end_b = turn_times[b]
        # after swap: a gets pb, b gets pa
        # check validity
        valid = True
        if pb is not None:
            if not is_free(pb, start_a, end_a):
                valid = False
        if pa is not None:
            if not is_free(pa, start_b, end_b):
                valid = False
        if valid:
            assignment[a], assignment[b] = pb, pa

    # Build timeline of (start, end, person) for turns, merging nothing yet
    # Now apply covers - covers override whoever during their period
    # We need a timeline function: given a datetime, determine who is on call
    # Build list of turn intervals sorted (they already are in order, contiguous or with gaps? Actually turns are contiguous: next starts when previous ends)
    # So turns form a contiguous timeline from turn_times[0][0] to turn_times[-1][1]

    cover_list = []
    for idx, c in enumerate(covers):
        cs = parse_dt(c["start"])
        ce = parse_dt(c["end"])
        cover_list.append((cs, ce, c["person"], idx))

    report_start = parse_dt(report["start"])
    report_end = parse_dt(report["end"])

    # Build event points: all turn boundaries within report range, plus cover boundaries within report range
    points_set = set()
    points_set.add(report_start)
    points_set.add(report_end)

    for (s, e) in turn_times:
        if report_start < e and s < report_end:
            if s > report_start and s < report_end:
                points_set.add(s)
            if e > report_start and e < report_end:
                points_set.add(e)

    for (cs, ce, p, idx) in cover_list:
        if report_start < ce and cs < report_end:
            if cs > report_start and cs < report_end:
                points_set.add(cs)
            if ce > report_start and ce < report_end:
                points_set.add(ce)

    sorted_points = sorted(points_set)

    # function to get base person (from turn assignment) at a given datetime t (t in [report_start, report_end))
    def turn_person_at(t):
        # find turn index containing t
        # turns are contiguous, first_start to turn_times[-1][1]
        if t < turn_times[0][0] or t >= turn_times[-1][1]:
            return None
        # binary search
        lo, hi = 0, turns - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            s, e = turn_times[mid]
            if t < s:
                hi = mid - 1
            elif t >= e:
                lo = mid + 1
            else:
                return assignment[mid]
        return None

    def cover_person_at(t):
        # later cover in list wins if overlapping
        result = None
        found = False
        for (cs, ce, p, idx) in cover_list:
            if cs <= t < ce:
                result = p
                found = True
        return (found, result)

    def person_at(t):
        found, p = cover_person_at(t)
        if found:
            return p
        return turn_person_at(t)

    # build segments between consecutive points, each segment has constant person (since boundaries captured)
    segments = []
    for i in range(len(sorted_points) - 1):
        s = sorted_points[i]
        e = sorted_points[i + 1]
        if s >= e:
            continue
        p = person_at(s)
        segments.append((s, e, p))

    # merge consecutive segments with same person
    stretches = []
    for seg in segments:
        s, e, p = seg
        if stretches and stretches[-1][2] == p:
            stretches[-1] = (stretches[-1][0], e, p)
        else:
            stretches.append([s, e, p])

    # compute points per person
    points_map = {p: 0 for p in people}

    def hours_with_weekend(s, e):
        # compute weighted hours between s and e, weekend days count double
        total = 0.0
        cur = s
        while cur < e:
            day_start = datetime(cur.year, cur.month, cur.day, 0, 0)
            day_end = day_start + timedelta(days=1)
            seg_end = min(e, day_end)
            dur_hours = (seg_end - cur).total_seconds() / 3600.0
            wd = cur.date().weekday()  # Monday=0 ... Sunday=6
            if wd >= 5:  # Saturday=5, Sunday=6
                dur_hours *= 2
            total += dur_hours
            cur = seg_end
        return total

    for s, e, p in stretches:
        if p is None:
            continue
        h = hours_with_weekend(s, e)
        pts = math.ceil(h - 1e-9)  # avoid floating point issues
        # but need to be careful with rounding - use exact fraction approach
        points_map[p] = points_map.get(p, 0) + pts

    # Output stretches
    out_stretches = []
    for s, e, p in stretches:
        out_stretches.append({
            "start": s.strftime("%Y-%m-%dT%H:%M"),
            "end": e.strftime("%Y-%m-%dT%H:%M"),
            "person": p
        })

    # points sorted by points desc, then by people order
    people_order = {p: i for i, p in enumerate(people)}
    points_list = [{"person": p, "points": points_map[p]} for p in people]
    points_list.sort(key=lambda x: (-x["points"], people_order[x["person"]]))

    return {"stretches": out_stretches, "points": points_list}
