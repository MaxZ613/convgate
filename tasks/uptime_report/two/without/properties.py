"""Properties of a right answer, for the grader that has no reference answer. Kinds 1, 2 and 3 are those of BRIEF.md."""
import json
import re
from datetime import datetime, timedelta

EPOCH = datetime(2000, 1, 1)
DAY = 1440
LAST = (datetime(2100, 1, 1) - EPOCH).days * DAY - 1
FOUR_YEARS = 1461 * DAY
NUMBERS = ("incidents", "excused", "down", "availability")


# Reading and writing the input. Times are minutes since 2000.

def _minute(text):
    gap = datetime.strptime(text, "%Y-%m-%d %H:%M") - EPOCH
    return gap.days * DAY + gap.seconds // 60


def _text(minute):
    return (EPOCH + timedelta(minutes=minute)).strftime("%Y-%m-%d %H:%M")


def _month_number(text):
    return int(text[:4]) * 12 + int(text[5:]) - 1


def _month_text(number):
    return f"{number // 12:04}-{number % 12 + 1:02}"


def _begin(number):
    return (datetime(number // 12, number % 12 + 1, 1) - EPOCH).days * DAY if number < 2100 * 12 else LAST + 1


def _months(data):
    """(first minute, minute after the last) of each month of the report."""
    first = _month_number(data["first_month"])
    return [(_begin(n), _begin(n + 1)) for n in range(first, first + data["months"])]


def _reports(data):
    return [(r["probe"], _minute(r["start"]), _minute(r["end"])) for r in data["reports"]]


def _windows(data):
    return [(_minute(w["start"]), _minute(w["end"]), _minute(w["announced"])) for w in data["maintenance"]]


def _with(data, reports=None, windows=None, **fields):
    new = {**data, **fields}
    new["reports"] = [{"probe": p, "start": _text(a), "end": _text(b)}
                      for p, a, b in (_reports(data) if reports is None else reports)]
    new["maintenance"] = [{"start": _text(a), "end": _text(b), "announced": _text(c)}
                          for a, b, c in (_windows(data) if windows is None else windows)]
    return new


def _common(a, b, c, d):
    """How many minutes [a, b) and [c, d) share."""
    return max(0, min(b, d) - max(a, c))


# Facts about one output

def check(data, output):
    # Kind 1 (shape): exactly the keys shown, one entry per month, numbers are integers.
    if type(output) is not dict or set(output) != {"months", "overall"}:
        return "the output does not have exactly the keys months and overall"
    rows, overall = output["months"], output["overall"]
    if type(rows) is not list or len(rows) != data["months"]:
        return "months does not have one entry per month"
    for row in rows:
        if type(row) is not dict or set(row) != {"month", *NUMBERS}:
            return "a month does not have exactly the five keys"
        if type(row["month"]) is not str or not re.fullmatch("[0-9]{4}-(0[1-9]|1[0-2])", row["month"]):
            return "a month is not written YYYY-MM"
        if any(type(row[key]) is not int or row[key] < 0 for key in NUMBERS[:3]):
            return "incidents, excused or down is not a whole number from 0"
    # Kind 1 (order, no repeats, names in the input): earliest month first, beginning with first_month.
    names = [row["month"] for row in rows]
    if names[0] != data["first_month"] or any(a >= b for a, b in zip(names, names[1:])):
        return "the months do not begin with first_month or are not in order"
    # Kind 1 (bounds): a share of the service time, in thousandths of a percent, or null.
    for value in [overall, *(row["availability"] for row in rows)]:
        if value is not None and (type(value) is not int or not 0 <= value <= 100_000):
            return "an availability is not null or a whole number from 0 to 100000"

    reports, windows, spans = _reports(data), _windows(data), _months(data)
    quorum, gap, least = data["quorum"], data["join_gap"], max(1, data["min_length"])
    starts = {a for _, a, _ in reports}
    services = []
    for row, (begin, end) in zip(rows, spans):
        name, incidents, excused, down = row["month"], row["incidents"], row["excused"], row["down"]
        # Kind 1 (bound): at most `allowance` minutes are excused in a month.
        if excused > data["allowance"]:
            return f"{name}: more minutes are excused than the allowance"
        # Kind 1 (bound): only minutes that windows cover are excused.
        if excused > sum(_common(a, b, begin, end) for a, b, _ in windows):
            return f"{name}: more minutes are excused than all windows have there"
        # Kind 2: excused minutes and down time are separate parts of the month.
        if excused + down > end - begin:
            return f"{name}: excused and down together are longer than the month"
        # Kind 1 (bound): an incident begins with a bad minute, and a run of those begins where some report starts.
        if incidents > sum(begin <= a < end for a in starts):
            return f"{name}: more incidents than starts of reports"
        # Kind 1 (bound): a bad minute needs `quorum` reports, and between two stretches lie at most join_gap minutes.
        minutes = sum(_common(a, b + 1, begin, end) for _, a, b in reports)
        if down > minutes // quorum + gap * max(0, len(reports) - 1):
            return f"{name}: more down time than the reports can give"
        # Kind 1 (bound): all incidents of a month but its last end in it, and none is shorter than min_length.
        if incidents and down + excused < (incidents - 1) * least + 1:
            return f"{name}: too little down time for so many incidents"
        services.append(end - begin - excused)
    # Kind 1: down time lies in an incident, and that begins at a report's start, in this month or before it.
    if not any(a < spans[0][0] for a in starts):
        begun = 0
        for row in rows:
            begun += row["incidents"]
            if row["down"] and not begun:
                return f"{row['month']}: down time, but no incident has begun"

    parts = [(row["month"], row["availability"], s, row["down"]) for row, s in zip(rows, services)]
    parts.append(("overall", overall, sum(services), sum(row["down"] for row in rows)))
    for name, value, service, down in parts:
        # Kind 1: availability is missing only without service time.
        if value is None and service:
            return f"{name}: null in spite of service time"
        # Kind 1 (upper bound only): rounded down, so never above the exact share.
        if value is not None and value * service > (service - down) * 100_000:
            return f"{name}: the availability is above the exact share"
    # Kind 1 (bounds): the overall share lies between the lowest and the highest of the months.
    values = [row["availability"] for row in rows if row["availability"] is not None]
    if values and min(values) < max(values) and not min(values) <= overall <= max(values):
        return "overall is not between the lowest and the highest month"
    return None


# Changed inputs

def changes(data, rng):
    found = [_add_outages(data, rng), _add_planned_outage(data, rng), _rewrite(data, rng)]
    others = [_lift_limit, _lift_limit, _drop_maintenance, _move_months, _move_months]
    rng.shuffle(others)
    found.append(next((new for new in (make(data, rng) for make in others) if new), None))
    return [new for new in found if new]


def _outage(rng, data, pieces, room):
    """Reports for bad minutes exactly in `pieces`, spans from 0 on with both ends included; at most `room` of them, or None."""
    quorum, last = data["quorum"], pieces[-1][1]
    known = sorted({r["probe"] for r in data["reports"]})
    fresh = [name for name in ("berlin", "x", "madrid", "yy", "seoul", "hanoi", "w", "perth", "turin", "bern", "kyoto")
             if name not in known]
    names = rng.sample(known, min(len(known), rng.randint(0, quorum + 1)))
    names = (names + fresh)[:quorum + 1]
    if len(names) < quorum + 1:
        names = (known + fresh)[:quorum + 1]
    reports = []
    for name in names[:quorum - 1]:
        reports.append((name, -rng.choice([0, rng.randint(0, 20)]), last + rng.choice([0, rng.randint(0, 20)])))
    for a, b in pieces:
        if b > a and rng.random() < 0.3:
            cut = rng.randrange(a, b)
            reports += [(names[-2], a, cut), (names[-1], cut + 1, b)]
        else:
            reports.append((names[-2], a, b))
    if quorum > 1 and len(reports) < room:
        reports.append((names[0], 0, last))
    return reports if len(reports) <= room else None


def _spot(rng, months, length):
    """A first minute for something `length` minutes long: anywhere in or near the report, often across a month's edge."""
    if rng.random() < 0.5:
        return rng.choice([rng.choice(months)[0], months[-1][1]]) - rng.randint(0, length)
    return rng.randint(months[0][0] - 2 * length, months[-1][1] + length)


def _clear(low, high, reports, windows, gap):
    """Whether no report is within join_gap of the minutes low to high, and no window has one of them."""
    return (low >= 0 and high < LAST and all(a > high + gap + 1 or b < low - gap - 1 for _, a, b in reports)
            and all(a > high or b <= low for a, b, _ in windows))


def _add_outages(data, rng):
    gap, least = data["join_gap"], max(1, data["min_length"])
    months, reports, windows = _months(data), _reports(data), _windows(data)
    half = max(1, (least - gap + 1) // 2)
    one, two = least + rng.randint(0, 9), least + rng.randint(0, 9)
    some = max(least, rng.choice([54, 108, 252, 279, 540, rng.randint(1, 900)]))
    # (the stretches, the incidents that they make)
    plans = [([(0, half - 1), (half + gap, 2 * half + gap - 1)], [(0, 2 * half + gap - 1)]),
             ([(0, one - 1), (one + gap + 1, one + gap + two)], [(0, one - 1), (one + gap + 1, one + gap + two)]),
             ([(0, least - 1)], [(0, least - 1)]),
             ([(0, some - 1)], [(0, some - 1)])]
    if least > 1:
        plans.append(([(0, least - 2)], []))
    rng.shuffle(plans)
    effect, added = [[0, 0] for _ in months], False
    for pieces, incidents in plans:
        new = _outage(rng, data, pieces, 60 - len(reports))
        if not new:
            continue
        low, high = min(a for _, a, _ in new), max(b for _, _, b in new)
        for _ in range(12):
            at = _spot(rng, months, pieces[-1][1] + 1)
            if _clear(at + low, at + high, reports, windows, gap):
                reports += [(p, at + a, at + b) for p, a, b in new]
                added = True
                for total, (begin, end) in zip(effect, months):
                    total[0] += sum(begin <= at + a < end for a, _ in incidents)
                    total[1] += sum(_common(at + a, at + b + 1, begin, end) for a, b in incidents)
                break
    if not added:
        return None
    rng.shuffle(reports)
    return "outages added " + json.dumps(effect), _with(data, reports=reports)


def _add_planned_outage(data, rng):
    gap, least, lead = data["join_gap"], max(1, data["min_length"]), data["notice"] * 60
    months, reports, windows = _months(data), _reports(data), _windows(data)
    if len(windows) == 30:
        return None
    for turn in range(40):
        length = max(least, rng.choice([least, 3 * gap + 3, rng.randint(1, 300)]))
        new = _outage(rng, data, [(0, length - 1)], 60 - len(reports))
        if not new:
            return None
        inner = rng.randint(0, length - 1)
        start, end = rng.choice([(0, length), (0, length - 1), (1, length), (-rng.randint(0, 60), length - 1),
                                 (length // 3, length - length // 3), (inner, length + rng.randint(0, 60))])
        if end <= start:
            continue
        at = _spot(rng, months, length)
        if windows and rng.random() < 0.4:
            at = rng.choice(windows)[1] + rng.randint(0, 3000)
        low, high = at + min(start, *(a for _, a, _ in new)), at + max(end, *(b for _, _, b in new))
        start, end = at + start, at + end
        if turn < 25 and not _common(start, end, months[0][0], months[-1][1]):
            continue
        if low - lead < 0 or not _clear(low, high, reports, windows, gap):
            continue
        # No other window may have a later minute in a month that the new one reaches.
        if any(_common(start, end, b, e) and _common(max(b, start), e, w[0], w[1]) for b, e in months for w in windows):
            continue
        windows.append((start, end, start - lead))
        if lead and len(windows) < 30:
            windows.append((low, high + 1, low - lead + 1))
        reports += [(p, at + a, at + b) for p, a, b in new]
        rng.shuffle(windows)
        rng.shuffle(reports)
        return ("planned outage added " + json.dumps([at, at + length, start, end]),
                _with(data, reports=reports, windows=windows))
    return None


def _rewrite(data, rng):
    """The same facts written differently, sometimes 4, 8, ... years earlier or later."""
    lead, quorum, least = data["notice"] * 60, data["quorum"], data["min_length"]
    reports, windows = _reports(data), _windows(data)
    probes = sorted({p for p, _, _ in reports})
    names = set()
    while len(names) < len(probes) + 1:
        names.add("".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(1, 12))))
    names = sorted(names)
    rng.shuffle(names)
    spare, renamed = names[-1], dict(zip(probes, names))
    reports = [(renamed[p], a, b) for p, a, b in reports]

    if reports and quorum < 10 and rng.random() < 0.5:
        cover = []
        for _, a, b in sorted(reports, key=lambda r: r[1:]):
            if cover and a <= cover[-1][2] + 1 and max(b, cover[-1][2]) - cover[-1][1] <= 7 * DAY:
                cover[-1] = (spare, cover[-1][1], max(b, cover[-1][2]))
            else:
                cover.append((spare, a, b))
        if len(reports) + len(cover) <= 60:
            reports += cover
            quorum += 1
    for i in rng.sample(range(len(reports)), len(reports)):
        if len(reports) == 60:
            break
        p, a, b = reports[i]
        if b > a and rng.random() < 0.6:
            cut = rng.randrange(a, b)
            reports[i] = (p, a, cut)
            reports.append((p, cut + 1, b))
        elif rng.random() < 0.7:
            c = rng.randint(a, b)
            reports.append((p, c, rng.randint(c, b)))

    for i, (a, b, c) in enumerate(windows):
        ahead = lead if a - c >= lead else min(a, rng.choice([lead - 1, lead - 1, rng.randrange(lead)]))
        windows[i] = (a, b, a - ahead)
    for a, b, c in list(windows):
        if len(windows) == 30:
            break
        if b - a > 1 and rng.random() < 0.5:
            cut = rng.randrange(a + 1, b)
            windows.remove((a, b, c))
            windows += [(a, cut, c), (cut, b, cut - (a - c))]
        elif a - c >= lead:
            d = rng.randrange(a, b)
            windows.append((d, rng.randint(d + 1, b), d - lead))
    if lead and reports and len(windows) < 30:
        _, a, b = rng.choice(reports)
        if b < LAST:
            windows.append((a, min(b + 1, a + 7 * DAY), a - min(a, lead - 1)))

    times = [t for _, a, b in reports for t in (a, b)] + [t for w in windows for t in w]
    first = _month_number(data["first_month"])
    steps = [n for n in range(-6, 7) if first + 48 * n >= 2000 * 12 and first + 48 * n + data["months"] <= 2100 * 12
             and all(0 <= t + n * FOUR_YEARS <= LAST for t in times)]
    step = rng.choice(steps)
    move = step * FOUR_YEARS
    reports = [(p, a + move, b + move) for p, a, b in reports]
    windows = [(a + move, b + move, c + move) for a, b, c in windows]
    rng.shuffle(reports)
    rng.shuffle(windows)
    return f"written differently {4 * step}", _with(
        data, reports=reports, windows=windows, quorum=quorum, first_month=_month_text(first + 48 * step),
        min_length=1 - least if least < 2 else least)


def _lift_limit(data, rng):
    windows, lead, planned = _windows(data), data["notice"] * 60, -1
    begin, end = rng.choice(months := _months(data))
    if rng.random() < 0.6 and begin >= lead and end <= LAST and len(windows) <= 25:
        planned = months.index((begin, end))
        while begin < end:
            stop = min(end, begin + rng.randint(6 * DAY + 288, 7 * DAY))
            windows.append((begin, stop, begin - lead))
            begin = stop
    elif not windows:
        return None
    rng.shuffle(windows)
    return f"no limit, whole month planned {planned}", _with(
        data, windows=windows, allowance=rng.choice([31 * DAY, 50_000]))


def _drop_maintenance(data, rng):
    return ("maintenance dropped", _with(data, windows=[])) if data["maintenance"] else None


def _move_months(data, rng):
    first, months = _month_number(data["first_month"]), data["months"]
    choices = [(a, b) for a in range(-2, months) for b in range(max(a, 0) + 1, months + 3)
               if (a, b) != (0, months) and b - a <= 12 and first + a >= 2000 * 12 and first + b <= 2100 * 12]
    later = [c for c in choices if c[0] > 0]
    a, b = rng.choice(later if later and rng.random() < 0.6 else choices)
    return f"months moved {a}", _with(data, first_month=_month_text(first + a), months=b - a)


# What a change does to the output

def compare(name, data, output, changed, changed_output):
    what, _, detail = name.partition(" added ")
    old, new = output["months"], changed_output["months"]
    if what == "outages":
        return _outages_added(data, output, changed_output, json.loads(detail))
    if what == "planned outage":
        return _planned_outage_added(data, output, changed_output, json.loads(detail))
    if name.startswith("written differently"):
        # Kind 3 (no effect): the order of the lists, the names of the probes, a report or window cut in two or repeated
        # in part, a late window, an announcement on the same side of the notice, one more probe with a report wherever there
        # is one while the quorum is one higher, and min_length 0 or 1. Kind 3 (a shift): 4 years on, months are as long.
        years = int(name.split()[-1])
        for a, b in zip(old, new):
            if b["month"] != _month_text(_month_number(a["month"]) + 12 * years):
                return "the months did not move with the shift"
            if not _same(a, b):
                return f"{a['month']}: the same facts written differently give another result"
        return None if output["overall"] == changed_output["overall"] else "the same facts give another overall"
    if name.startswith("months moved"):
        # Kind 3 (no effect): incidents are worked out over all time and the allowance is per month, so a month's entry does
        # not depend on which other months are in the report.
        before = {row["month"]: row for row in old}
        for row in new:
            if row["month"] in before and row != before[row["month"]]:
                return f"{row['month']}: its entry depends on the other months of the report"
        return None
    if name == "maintenance dropped":
        for a, b in zip(old, new):
            # Kind 3: incidents come from the reports alone; without windows nothing is excused.
            if b["incidents"] != a["incidents"] or b["excused"]:
                return f"{a['month']}: wrong incidents or excused minutes once the maintenance is dropped"
            # Kind 3: only minutes that were excused can become down time.
            if not a["down"] <= b["down"] <= a["down"] + a["excused"] or not a["excused"] and not _same(a, b):
                return f"{a['month']}: the down time does not fit the maintenance that was dropped"
        return None
    return _limit_lifted(data, output, changed_output, int(name.split()[-1]))


def _same(a, b):
    return all(a[key] == b[key] for key in NUMBERS)


def _drop(before, after, service, more):
    """Whether an availability fell as `more` down minutes make it fall; rounding leaves less than 1 of play either way."""
    if before is None or after is None:
        return before is after
    return abs((before - after) * service - more * 100_000) < service


def _outages_added(data, output, changed_output, effect):
    service = 0
    for a, b, (begin, end), (incidents, down) in zip(output["months"], changed_output["months"], _months(data), effect):
        # Kind 3 (items added): outages away from all reports and windows. join_gap minutes between two stretches make one
        # incident, one more makes two; min_length minutes are enough, one less has no effect.
        if b["incidents"] != a["incidents"] + incidents:
            return f"{a['month']}: added outages with {incidents} incidents, but incidents went {a['incidents']} -> {b['incidents']}"
        if b["down"] != a["down"] + down or b["excused"] != a["excused"]:
            return f"{a['month']}: added {down} minutes of outage, but down went {a['down']} -> {b['down']}"
        # Kind 3: with the same service time the availability falls by the share of the added minutes.
        if not _drop(a["availability"], b["availability"], end - begin - a["excused"], down):
            return f"{a['month']}: the availability did not fall by the added share"
        service += end - begin - a["excused"]
    if not _drop(output["overall"], changed_output["overall"], service, sum(down for _, down in effect)):
        return "overall did not fall by the added share"
    return None


def _planned_outage_added(data, output, changed_output, spans):
    first, stop, start, end = spans
    for a, b, (begin, after) in zip(output["months"], changed_output["months"], _months(data)):
        # Kind 3 (item added): incidents come from the reports alone, so an excused one counts, in the month of its first minute.
        if b["incidents"] != a["incidents"] + (begin <= first < after):
            return f"{a['month']}: wrong number of incidents after one with maintenance was added"
        # Kind 3 (item added): a valid window after all others of the month adds its minutes, as far as the allowance goes.
        more = min(_common(start, end, begin, after), data["allowance"] - a["excused"])
        if b["excused"] != a["excused"] + more:
            return f"{a['month']}: a later window was added, but excused went {a['excused']} -> {b['excused']}"
        # Kind 3 (items added): the earliest of the window's minutes are the excused ones; the rest of the outage is down time.
        from_ = max(start, begin)
        down = _common(first, stop, begin, after) - _common(first, stop, from_, from_ + more)
        if b["down"] != a["down"] + down:
            return f"{a['month']}: an outage with maintenance was added, but down went {a['down']} -> {b['down']}"
        # Kind 3: with the same service time the availability falls by the share of the added minutes.
        if not more and not _drop(a["availability"], b["availability"], after - begin - a["excused"], down):
            return f"{a['month']}: the availability did not fall by the added share"
    return None


def _limit_lifted(data, output, changed_output, planned):
    for i, (a, b, (begin, end)) in enumerate(zip(output["months"], changed_output["months"], _months(data))):
        # Kind 3: incidents come from the reports alone.
        if b["incidents"] != a["incidents"]:
            return f"{a['month']}: maintenance changed the number of incidents"
        if i == planned:
            # Kind 3 (items added): valid windows over the whole month, and no limit. All is excused, no service time is left.
            if (b["excused"], b["down"], b["availability"]) != (end - begin, 0, None):
                return f"{a['month']}: windows were added over the whole month, but it still has service time"
            continue
        # Kind 3: the allowance only cuts off what is excused without it, in each month by itself.
        if a["excused"] != min(b["excused"], data["allowance"]):
            return f"{a['month']}: {b['excused']} excused without a limit, but {a['excused']} with it"
        # Kind 3: each further excused minute takes away at most one minute of down time.
        if not 0 <= a["down"] - b["down"] <= b["excused"] - a["excused"]:
            return f"{a['month']}: the down time does not fit the further excused minutes"
        if a["excused"] == b["excused"] and not _same(a, b):
            return f"{a['month']}: the limit was not reached, but lifting it changed the entry"
    # Kind 3 (items added): with its only month planned, the report has no service time.
    if planned == 0 and len(output["months"]) == 1 and changed_output["overall"] is not None:
        return "no service time is left, but there is an overall availability"
    return None
