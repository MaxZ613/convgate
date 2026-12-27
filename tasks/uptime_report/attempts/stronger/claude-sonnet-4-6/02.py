def solve(data):
    from datetime import datetime
    from collections import defaultdict

    def parse_time(s):
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
        epoch = datetime(2000, 1, 1, 0, 0)
        return int((dt - epoch).total_seconds() // 60)

    def month_range(year, month):
        epoch = datetime(2000, 1, 1, 0, 0)
        start = datetime(year, month, 1, 0, 0)
        ny = year + (1 if month == 12 else 0)
        nm = 1 if month == 12 else month + 1
        end = datetime(ny, nm, 1, 0, 0)
        s = int((start - epoch).total_seconds() // 60)
        e = int((end - epoch).total_seconds() // 60)
        return s, e

    fy, fm = map(int, data['first_month'].split('-'))
    num_months = data['months']
    months = []
    for i in range(num_months):
        y = fy + (fm - 1 + i) // 12
        m = (fm - 1 + i) % 12 + 1
        months.append((y, m))

    quorum = data['quorum']
    join_gap = data['join_gap']
    min_length = data['min_length']
    notice = data['notice']
    allowance = data['allowance']

    probe_intervals = defaultdict(list)
    for r in data['reports']:
        s = parse_time(r['start'])
        e = parse_time(r['end']) + 1
        probe_intervals[r['probe']].append((s, e))

    def merge_intervals(intervals):
        if not intervals:
            return []
        intervals = sorted(intervals)
        merged = [list(intervals[0])]
        for s, e in intervals[1:]:
            if s <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], e)
            else:
                merged.append([s, e])
        return merged

    event_map = defaultdict(int)
    for probe, ivs in probe_intervals.items():
        for s, e in merge_intervals(ivs):
            event_map[s] += 1
            event_map[e] -= 1

    bad_intervals = []
    count = 0
    seg_start = None
    for t in sorted(event_map.keys()):
        if count >= quorum and seg_start is not None:
            bad_intervals.append((seg_start, t))
        count += event_map[t]
        if count >= quorum:
            seg_start = t
        else:
            seg_start = None

    incidents = []
    if bad_intervals:
        cs, ce = bad_intervals[0]
        for s, e in bad_intervals[1:]:
            if s - ce <= join_gap:
                ce = max(ce, e)
            else:
                incidents.append((cs, ce))
                cs, ce = s, e
        incidents.append((cs, ce))

    incidents = [(s, e) for s, e in incidents if e - s >= min_length]

    valid_windows = []
    for w in data['maintenance']:
        ws = parse_time(w['start'])
        we = parse_time(w['end'])
        wa = parse_time(w['announced'])
        if wa + notice * 60 <= ws:
            valid_windows.append((ws, we))

    month_results = []
    total_service = 0
    total_down = 0

    for (y, m) in months:
        ms, me = month_range(y, m)

        win_in_month = []
        for ws, we in valid_windows:
            ns, ne = max(ws, ms), min(we, me)
            if ns < ne:
                win_in_month.append((ns, ne))

        win_in_month.sort()
        merged_win = []
        for s, e in win_in_month:
            if merged_win and s <= merged_win[-1][1]:
                merged_win[-1] = (merged_win[-1][0], max(merged_win[-1][1], e))
            else:
                merged_win.append([s, e])

        excused = []
        rem = allowance
        for s, e in merged_win:
            if rem <= 0:
                break
            take = min(e - s, rem)
            excused.append((s, s + take))
            rem -= take

        excused_min = sum(e - s for s, e in excused)
        service_time = (me - ms) - excused_min

        inc_count = sum(1 for s, e in incidents if ms <= s < me)

        down = 0
        for inc_s, inc_e in incidents:
            is_ = max(inc_s, ms)
            ie_ = min(inc_e, me)
            if is_ >= ie_:
                continue
            overlap = ie_ - is_
            for es, ee in excused:
                xs, xe = max(is_, es), min(ie_, ee)
                if xs < xe:
                    overlap -= xe - xs
            down += overlap

        avail = None if service_time == 0 else (service_time - down) * 100000 // service_time

        month_results.append({
            "month": f"{y:04d}-{m:02d}",
            "incidents": inc_count,
            "excused": excused_min,
            "down": down,
            "availability": avail
        })

        total_service += service_time
        total_down += down

    overall = None if total_service == 0 else (total_service - total_down) * 100000 // total_service

    return {"months": month_results, "overall": overall}
