from datetime import datetime, timedelta, date
from collections import deque
import math

def solve(data):
    people = data["people"]
    first_day = data["first_day"]
    handover = data["handover"]
    turn_days = data["turn_days"]
    turns = data["turns"]
    days_off = data.get("days_off", [])
    swaps = data.get("swaps", [])
    covers = data.get("covers", [])
    report = data["report"]

    def parse_date(s):
        return datetime.strptime(s, "%Y-%m-%d")

    def parse_dt(s):
        return datetime.strptime(s, "%Y-%m-%dT%H:%M")

    hh, mm = map(int, handover.split(":"))
    fd = parse_date(first_day)
    start0 = fd + timedelta(hours=hh, minutes=mm)

    turn_len = timedelta(days=turn_days)

    # turn boundaries
    turn_start = [None] * (turns + 1)  # 1-indexed
    for i in range(1, turns + 1):
        turn_start[i] = start0 + turn_len * (i - 1)
    # turn i covers [turn_start[i], turn_start[i]+turn_len)

    def turn_end(i):
        return turn_start[i] + turn_len

    # days off: map person -> set of dates
    days_off_map = {}
    for d in days_off:
        p = d["person"]
        dt = parse_date(d["date"]).date()
        days_off_map.setdefault(p, set()).add(dt)

    def is_free(person, i):
        # turn i spans turn_start[i] to turn_end(i)
        s = turn_start[i]
        e = turn_end(i)
        offs = days_off_map.get(person)
        if not offs:
            return True
        # check each date touched
        d = s.date()
        end_date = e.date()
        # turn occupies [s, e), need to check all dates where any part of turn falls
        cur = d
        while cur < end_date or (cur == end_date and False):
            if cur in offs:
                return False
            cur = cur + timedelta(days=1)
        # also check if e exactly at midnight, end_date shouldn't be included since excluded end
        # the loop above goes while cur < end_date, covering s.date() ... end_date-1
        return True

    # Plan turns
    queue = deque(people)
    plan = [None] * (turns + 1)  # person or None (vacant)
    last_person = None

    for i in range(1, turns + 1):
        chosen = None
        n = len(queue)
        for _ in range(n):
            cand = queue[0]
            queue.rotate(-1)
            if cand == last_person:
                continue
            if is_free(cand, i):
                chosen = cand
                break
        if chosen is not None:
            # move chosen to back: remove it from queue (it's somewhere in queue now since rotated back to original order)
            # queue currently is back to original order after n rotations
            # find chosen and move to back
            idx = None
            for k in range(len(queue)):
                if queue[k] == chosen:
                    idx = k
                    break
            # remove and append
            temp = list(queue)
            temp.pop(idx)
            temp.append(chosen)
            queue = deque(temp)
            plan[i] = chosen
            last_person = chosen
        else:
            plan[i] = None
            last_person = None
            # queue unchanged - but we rotated it back to original after n rotations, which is correct

    # Apply swaps
    for a, b in swaps:
        pa = plan[a]
        pb = plan[b]
        # determine validity
        # if pa is not None, must be free for turn b
        # if pb is not None, must be free for turn a
        valid = True
        if pa is not None:
            if not is_free(pa, b):
                valid = False
        if valid and pb is not None:
            if not is_free(pb, a):
                valid = False
        if valid:
            plan[a] = pb
            plan[b] = pa
        # else void, no change

    # Now build schedule of who's on call at any given time, as list of (start, end, person_or_None)
    # from turns
    schedule = []
    for i in range(1, turns + 1):
        schedule.append([turn_start[i], turn_end(i), plan[i]])

    # Apply covers - later covers override earlier ones on overlap
    # We'll build a timeline using event points
    cover_list = []
    for c in covers:
        s = parse_dt(c["start"])
        e = parse_dt(c["end"])
        cover_list.append((s, e, c["person"]))

    # Collect all boundary points
    points_set = set()
    for s, e, p in schedule:
        points_set.add(s)
        points_set.add(e)
    for s, e, p in cover_list:
        points_set.add(s)
        points_set.add(e)

    rep_start = parse_dt(report["start"])
    rep_end = parse_dt(report["end"])
    points_set.add(rep_start)
    points_set.add(rep_end)

    # filter points within [rep_start, rep_end]
    pts = sorted(p for p in points_set if rep_start <= p <= rep_end)

    # also need points that fall within report but weren't added - but schedule should cover whole report range since report within rota
    if not pts or pts[0] != rep_start:
        pts = [rep_start] + pts
    if pts[-1] != rep_end:
        pts = pts + [rep_end]

    # build segments between consecutive points, determine who's on call for each
    def base_person_at(t):
        # t is a time point, find which turn covers it (t in [turn_start[i], turn_end(i)))
        # binary search
        lo, hi = 1, turns
        # linear is fine given turns <=60
        for i in range(1, turns + 1):
            if turn_start[i] <= t < turn_end(i):
                return plan[i]
        return None

    def cover_person_at(t):
        result = None
        for s, e, p in cover_list:
            if s <= t < e:
                result = p  # later covers override
        return result

    segments = []
    for idx in range(len(pts) - 1):
        s = pts[idx]
        e = pts[idx + 1]
        if s >= e:
            continue
        # sample at s
        cp = cover_person_at(s)
        if cp is not None:
            person = cp
        else:
            person = base_person_at(s)
        segments.append([s, e, person])

    # merge consecutive segments with same person
    merged = []
    for seg in segments:
        if merged and merged[-1][2] == seg[2] and merged[-1][1] == seg[0]:
            merged[-1][1] = seg[1]
        else:
            merged.append(seg)

    # compute points per person
    points_map = {p: 0.0 for p in people}

    def hours_with_weekend(s, e):
        # compute total "weighted hours" between s and e, weekend days count double
        total = 0.0
        cur = s
        while cur < e:
            # find end of current day
            day_start = datetime(cur.year, cur.month, cur.day)
            next_day = day_start + timedelta(days=1)
            seg_end = min(e, next_day)
            dur_hours = (seg_end - cur).total_seconds() / 3600.0
            weekday = cur.weekday()  # Monday=0 ... Sunday=6
            if weekday in (5, 6):
                total += dur_hours * 2
            else:
                total += dur_hours
            cur = seg_end
        return total

    for s, e, person in merged:
        if person is None:
            continue
        hrs = hours_with_weekend(s, e)
        pts_val = math.ceil(hrs - 1e-9)  # round up, careful with floating point
        # better: use exact rounding - since all durations are in minutes, let's compute more precisely
        points_map[person] += pts_val

    # Recompute precisely to avoid float issues: use Fraction-like approach with minutes
    from fractions import Fraction

    points_map2 = {p: 0 for p in people}

    def hours_with_weekend_exact(s, e):
        total = Fraction(0)
        cur = s
        while cur < e:
            day_start = datetime(cur.year, cur.month, cur.day)
            next_day = day_start + timedelta(days=1)
            seg_end = min(e, next_day)
            dur_minutes = Fraction(int((seg_end - cur).total_seconds()), 60)
            dur_hours = dur_minutes / 60
            weekday = cur.weekday()
            if weekday in (5, 6):
                total += dur_hours * 2
            else:
                total += dur_hours
            cur = seg_end
        return total

    for s, e, person in merged:
        if person is None:
            continue
        hrs = hours_with_weekend_exact(s, e)
        # ceiling of a Fraction
        num = hrs.numerator
        den = hrs.denominator
        ceil_val = -(-num // den)
        points_map2[person] += ceil_val

    # Build output
    def fmt(dt):
        return dt.strftime("%Y-%m-%dT%H:%M")

    stretches_out = []
    for s, e, person in merged:
        stretches_out.append({
            "start": fmt(s),
            "end": fmt(e),
            "person": person
        })

    # points output: sorted by points desc, then order of people
    people_order = {p: idx for idx, p in enumerate(people)}
    points_list = [{"person": p, "points": points_map2[p]} for p in people]
    points_list.sort(key=lambda x: (-x["points"], people_order[x["person"]]))

    return {
        "stretches": stretches_out,
        "points": points_list
    }
