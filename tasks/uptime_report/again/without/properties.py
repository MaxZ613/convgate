"""Properties of a right answer, for the grader without a reference answer.

Kinds: 1 a fact about the output, 2 a total that is conserved, 3 the known effect of a change of the input.
Times are whole minutes since 2000-01-01 00:00. Ranges are (start, stop) with stop not included.
"""
import re
from copy import deepcopy
from datetime import datetime, timedelta

ORIGIN = datetime(2000, 1, 1)
LIMIT = (datetime(2100, 1, 1) - ORIGIN).days * 1440
WEEK = 7 * 1440
LONGEST_MONTH = 31 * 1440


def _minute(text):
    gap = datetime.strptime(text, "%Y-%m-%d %H:%M") - ORIGIN
    return gap.days * 1440 + gap.seconds // 60


def _text(minute):
    return (ORIGIN + timedelta(minutes=minute)).strftime("%Y-%m-%d %H:%M")


def _index(name):
    return int(name[:4]) * 12 + int(name[5:]) - 1


def _name(index):
    return f"{index // 12}-{index % 12 + 1:02}"


def _begin(index):
    return (datetime(index // 12, index % 12 + 1, 1) - ORIGIN).days * 1440 if index < 2100 * 12 else LIMIT


def _calendar(data):
    """(first minute, minute after the last) of each month of the report."""
    first = _index(data["first_month"])
    return [(_begin(i), _begin(i + 1)) for i in range(first, first + data["months"])]


def _common(a, b):
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def _report(probe, start, stop):
    return {"probe": probe, "start": _text(start), "end": _text(stop - 1)}


def _window(start, stop, lead):
    return {"start": _text(start), "end": _text(stop), "announced": _text(start - lead)}


def _covered(item, report):
    return _minute(item["start"]), _minute(item["end"]) + report


# ---------------------------------------------------------------- the output alone

def check(data, output):
    # Kind 1. Output: objects have exactly the keys shown, one entry per month, whole numbers.
    if type(output) is not dict or set(output) != {"months", "overall"}:
        return "not an object with the keys months and overall"
    rows, overall = output["months"], output["overall"]
    if type(rows) is not list or len(rows) != data["months"]:
        return "not one entry per month"
    for row in rows:
        if type(row) is not dict or set(row) != {"month", "incidents", "excused", "down", "availability"}:
            return "a month does not have exactly the five keys"
        if type(row["month"]) is not str or not re.fullmatch("20[0-9]{2}-(0[1-9]|1[0-2])", row["month"]):
            return "month is not written as YYYY-MM"
        if any(type(row[key]) is not int or row[key] < 0 for key in ("incidents", "excused", "down")):
            return "a count is not a whole number from 0"
    for value in [overall, *(row["availability"] for row in rows)]:
        # Kind 1. Availability: a share of the service time in thousandths of a percent, or null.
        if value is not None and (type(value) is not int or not 0 <= value <= 100_000):
            return "an availability is neither null nor a whole number from 0 to 100000"
    # Kind 1. Output: the months are in order, from the first month of the report.
    names = [row["month"] for row in rows]
    if names[0] != data["first_month"] or any(a >= b for a, b in zip(names, names[1:])):
        return "the months are not in order from first_month"

    sizes = [stop - start for start, stop in _calendar(data)]
    shortest = max(1, data["min_length"])
    for row, size in zip(rows, sizes):
        # Kind 1. Maintenance: at most allowance minutes are excused in a month.
        if row["excused"] > data["allowance"]:
            return f"{row['month']}: more excused than the allowance"
        # Kind 1. Availability: down time lies in the service time, so it and the excused minutes fit in the month.
        if row["down"] + row["excused"] > size:
            return f"{row['month']}: more down and excused minutes than the month has"
        # Kind 1. Incidents: all but the last that begin in a month also end there, each has min_length minutes or more,
        # and more than join_gap minutes lie between two.
        others = row["incidents"] - 1
        if others >= 0 and others * shortest + 1 > row["down"] + row["excused"]:
            return f"{row['month']}: too little down and excused time for its incidents"
        if others > 0 and others * (shortest + data["join_gap"] + 1) + 1 > size:
            return f"{row['month']}: more incidents than fit in the month"
        # Kind 1. Availability: null is only for a month without service time, so nearly all of it is excused.
        if row["availability"] is None and (row["down"] or row["excused"] < 28 * 1440):
            return f"{row['month']}: null, but it has service time"
        # Kind 1, an upper bound. Availability: rounded down, and the service time is at most the whole month.
        if row["availability"] is not None and (100_000 - row["availability"]) * size < 100_000 * row["down"]:
            return f"{row['month']}: availability too high for the down time"
    # Kind 1. Incidents: every incident begins at the start of some report.
    if sum(row["incidents"] for row in rows) > len(data["reports"]):
        return "more incidents than reports"
    # Kind 2. Incidents: down time is minutes in reports, or in a gap of at most join_gap minutes after one.
    minutes = sum(stop - start for start, stop in (_covered(r, 1) for r in data["reports"]))
    down = sum(row["down"] for row in rows)
    if down > minutes + data["join_gap"] * len(data["reports"]):
        return "more down time than the reports can give"
    # Kind 2. Maintenance: only minutes in windows are excused.
    if sum(row["excused"] for row in rows) > sum(stop - start for start, stop in
                                                (_covered(w, 0) for w in data["maintenance"])):
        return "more excused minutes than the windows have"
    # Kind 1. Availability: overall uses the added up times, so it lies between the lowest and the highest month, and
    # is null only if all months are.
    known = [row["availability"] for row in rows if row["availability"] is not None]
    if (overall is None) != (not known):
        return "overall and the months disagree on whether there is service time"
    if known and not min(known) <= overall <= max(known):
        return "overall is not between the lowest and the highest month"
    # Kind 1, an upper bound. Availability: as for a month.
    if known and (100_000 - overall) * sum(sizes) < 100_000 * down:
        return "overall is too high for the down time"
    return None


# ---------------------------------------------------------------- changes of the input

def changes(data, rng):
    made = [("no effect", _no_effect(data, rng)), _incident(data, rng), _maintenance(data, rng),
            ("other months", _other_months(data, rng))]
    return [change for change in made if change and change[1]]


def _new_probes(data, number):
    used, names, i = {r["probe"] for r in data["reports"]}, [], 0
    while len(names) < number:
        name = "new" + chr(97 + i // 26) + chr(97 + i % 26)
        if name not in used:
            names.append(name)
        i += 1
    return names


def _near_reports(data, pad=0):
    """Minutes in reports, and those with too few minutes to a report to be sure of a separate incident."""
    pad += data["join_gap"] + 1
    return [(start - pad, stop + pad) for start, stop in (_covered(r, 1) for r in data["reports"])]


def _windows(data):
    return [_covered(w, 0) for w in data["maintenance"]]


def _fits(start, stop, taken, margin=0):
    return start >= margin and stop + margin < LIMIT and not any(_common((start, stop), t) for t in taken)


def _free_place(rng, data, length, taken, margin=0):
    """The start of a free range of this length in the months of the report or across one of their limits, or None."""
    months = _calendar(data)
    if rng.random() < 0.6:
        limits = [months[0][0], *(stop for _, stop in months)]
        places = [limit - back for limit in limits
                  for back in (0, 1, length - 1, length, rng.randint(0, length))]
        # At least one minute has to lie in the report.
        places = [p for p in places if p < months[-1][1] and p + length > months[0][0]
                  and _fits(p, p + length, taken, margin)]
        if places:
            return rng.choice(places)
    gaps, at = [], max(months[0][0], margin)
    end = min(months[-1][1], LIMIT - margin - 1)
    for start, stop in sorted(taken):
        if min(start, end) - at >= length:
            gaps.append((at, min(start, end)))
        at = max(at, stop)
    if end - at >= length:
        gaps.append((at, end))
    if not gaps:
        return None
    start, stop = rng.choice(gaps)
    return rng.choice([start, stop - length, rng.randint(start, stop - length), rng.randint(start, stop - length)])


def _split(rng, start, stop):
    """Two ranges that together cover exactly this one: touching, overlapping, or one inside the other."""
    if stop - start < 2:
        return [(start, stop), (start, stop)]
    middle = rng.randint(start + 1, stop - 1)
    return rng.choice([[(start, middle), (middle, stop)], [(start, middle), (middle, stop)],
                       [(start, middle), (rng.randint(start, middle), stop)],
                       [(start, stop), (rng.randint(start, middle - 1), middle)]])


def _no_effect(data, rng):
    new = deepcopy(data)
    reports, windows = new["reports"], new["maintenance"]
    quorum, months = data["quorum"], _calendar(data)
    probes = _new_probes(data, quorum)

    def add_reports(added):
        if len(reports) + len(added) <= 60:
            reports.extend(added)

    # Incidents: one shorter than min_length is discarded.
    length = data["min_length"] - 1
    if length > 0:
        start = _free_place(rng, new, length, _near_reports(new))
        if start is not None:
            add_reports([_report(probe, start, start + length) for probe in probes])
    # Incidents: a minute is bad only if quorum different probes cover it.
    if quorum > 1:
        length = max(1, data["min_length"]) + rng.randint(0, 60)
        start = _free_place(rng, new, length, _near_reports(new))
        if start is not None:
            add_reports([_report(probe, start, start + length) for probe in [*probes[1:], probes[1]]])
    # Incidents, Output: what lies wholly outside the months of the report is not in any of them.
    length = max(1, data["min_length"]) + rng.randint(0, 5)
    start = rng.choice([months[0][0] - length, months[-1][1]])
    if _fits(start, start + length, _near_reports(new)):
        add_reports([_report(probe, start, start + length) for probe in probes])
    # Incidents: a report split in two that cover the same minutes.
    for i in rng.sample(range(len(data["reports"])), min(len(data["reports"]), 4)):
        if len(reports) < 60:
            probe = reports[i]["probe"]
            one, two = _split(rng, *_covered(reports[i], 1))
            reports[i] = _report(probe, *one)
            reports.append(_report(probe, *two))
    # Maintenance: a window split in two that cover the same minutes and were announced as long before.
    for i in rng.sample(range(len(data["maintenance"])), min(len(data["maintenance"]), 2)):
        if len(windows) < 30:
            lead = _minute(windows[i]["start"]) - _minute(windows[i]["announced"])
            one, two = _split(rng, *_covered(windows[i], 0))
            windows[i] = _window(*one, lead)
            windows.append(_window(*two, lead))
    # Maintenance: a window announced less than notice hours before is as if there had been none.
    if data["notice"] and len(windows) < 30:
        lead = data["notice"] * 60 - rng.choice([1, 1, rng.randint(1, data["notice"] * 60)])
        near = [_minute(r["start"]) for r in data["reports"]]
        near = [m for m in near if months[0][0] <= m < months[-1][1]] or [rng.randrange(months[0][0], months[-1][1])]
        start = rng.choice(near) - rng.randint(0, 60)
        stop = start + rng.randint(1, 600)
        if start >= lead and stop < LIMIT:
            windows.append(_window(start, stop, lead))
    # Maintenance: a window that ends when the report begins, or begins when it ends, covers none of its minutes.
    if len(windows) < 30:
        length, lead = rng.randint(1, 600), data["notice"] * 60
        start = rng.choice([months[0][0] - length, months[-1][1]])
        if start >= lead and start + length < LIMIT:
            windows.append(_window(start, start + length, lead))
    # Input: both lists are in no particular order. The names of the probes only tell them apart.
    names = sorted({r["probe"] for r in reports})
    letters = rng.sample("abcdefghijklmnopqrstuvwxyz", 26)
    other = {name: "p" + letters[i % 26] + letters[i // 26] for i, name in enumerate(names)}
    for report in reports:
        report["probe"] = other[report["probe"]]
    rng.shuffle(reports)
    rng.shuffle(windows)
    return new


def _incident(data, rng):
    """Bad minutes far from all reports and outside all windows: one incident of two stretches, or two incidents.

    The last two reports of the changed input are the two stretches; the other new probes cover at least the same.
    """
    quorum, gap, least = data["quorum"], data["join_gap"], max(1, data["min_length"])
    apart = rng.random() < 0.35
    if apart:
        one, two, gap = least + rng.choice([0, 0, rng.randint(0, 60)]), least + rng.choice([0, 5]), gap + 1
    else:
        both = max(2, least - gap) + rng.choice([0, 0, rng.randint(0, 90)])
        one = rng.randint(1, both - 1)
        two = both - one
    length = one + gap + two
    margin = rng.randint(0, 20) if quorum > 1 else 0
    if length > WEEK - 100 or len(data["reports"]) + quorum + 1 > 60:
        return None
    near = _near_reports(data, margin)
    start = _free_place(rng, data, length, near + _windows(data), margin)
    if start is None:
        return None
    stop = start + length
    new = deepcopy(data)
    *others, exact = _new_probes(data, quorum)
    new["reports"] += [_report(p, start - rng.randint(0, margin), stop + rng.randint(0, margin)) for p in others]
    new["reports"] += [_report(exact, start, start + one), _report(exact, stop - two, stop)]
    lead = data["notice"] * 60
    if not apart and rng.random() < 0.6 and len(data["maintenance"]) < 30:
        size = rng.randint(1, 240)
        inside = rng.randint(start, stop - 1)
        first, after = rng.choice([(start - size, start), (start - size, start + 1), (stop - 1, stop + size),
                                   (stop, stop + size), (start, stop), (start - 5, stop + 5),
                                   (inside, min(stop, inside + size))])
        if first >= lead and _fits(first, after, _near_reports(data) + _windows(data)):
            new["maintenance"].append(_window(first, after, lead))
    return "two incidents" if apart else "one incident", new


def _maintenance(data, rng):
    lead, months, taken = data["notice"] * 60, _calendar(data), _windows(data)
    kind = rng.choice(["quiet window", "quiet window", "quiet window", "last window", "last window", "whole month"])
    new = deepcopy(data)
    if kind == "whole month" and len(taken) <= 25:
        start, stop = rng.choice(months)
        if start >= lead and stop < LIMIT:
            new["maintenance"] += [_window(at, min(at + WEEK, stop), lead) for at in range(start, stop, WEEK)]
            new["allowance"] = 50_000
            return kind, new
    if len(taken) == 30:
        return None
    if kind == "last window":
        places = []
        for month in months:
            ends = [stop for start, stop in taken if _common((start, stop), month)]
            if ends and max(ends) < month[1]:
                places.append((max(ends), month[1]))
        if places:
            start, limit = rng.choice(places)
            stop = min(limit, LIMIT - 1, start + rng.choice([rng.randint(1, 600), rng.randint(600, WEEK)]))
            if lead <= start < stop:
                new["maintenance"].append(_window(start, stop, lead))
                return kind, new
    taken = taken + _near_reports(data)
    for size in (rng.choice([WEEK, rng.randint(1440, WEEK), rng.randint(1, 1440)]), rng.randint(60, 1440), 1):
        start = _free_place(rng, data, size, taken)
        if start is not None and start >= lead:
            new["maintenance"].append(_window(start, start + size, lead))
            return "quiet window", new
    return None


def _other_months(data, rng):
    first, after = _index(data["first_month"]), _index(data["first_month"]) + data["months"]
    ranges = [(a, b) for a in (first - 1, first, first + 1, after - 1) for b in (after - 1, after, after + 1)
              if a != first and a < b and max(a, first) < min(b, after) and a >= 2000 * 12 and b <= 2100 * 12 and b - a <= 12]
    if not ranges:
        return None
    a, b = rng.choice(ranges)
    return {**deepcopy(data), "first_month": _name(a), "months": b - a}


# ---------------------------------------------------------------- two outputs

def compare(name, data, output, changed, changed_output):
    if name == "no effect":
        # Kind 3. The rule for each part of the change stands beside it in _no_effect.
        return None if output == changed_output else "a change without effect changed the answer"
    old, new = output["months"], changed_output["months"]
    if name == "other months":
        # Kind 3. Incidents: worked out over all time, before months. Maintenance: the allowance is for each month.
        # So the months in both reports are the same.
        before = {row["month"]: row for row in old}
        shared = [row for row in new if row["month"] in before]
        if not shared:
            return "the two reports share no month"
        if any(row != before[row["month"]] for row in shared):
            return "a month depends on which other months are in the report"
        return None
    if [row["month"] for row in old] != [row["month"] for row in new]:
        return "the months changed"
    months = _calendar(data)
    added = [_covered(w, 0) for w in changed["maintenance"][len(data["maintenance"]):]]
    if name in ("one incident", "two incidents"):
        reason = _compare_incident(name, data, changed, months, added, old, new)
    elif name == "whole month":
        reason = _compare_whole_month(months, added, old, new)
    else:
        reason = _compare_window(name, data, months, added[0], old, new)
    return reason or _compare_shares(output, changed_output)


def _compare_incident(name, data, changed, months, added, old, new):
    stretches = [_covered(r, 1) for r in changed["reports"][-2:]]
    # Kind 3. Incidents: stretches with join_gap minutes between them are one incident, down from its first bad minute to
    # its last; with one more they are two. All other reports are farther away.
    parts = stretches if name == "two incidents" else [(stretches[0][0], stretches[1][1])]
    for month, a, b in zip(months, old, new):
        # Kind 3. Output: an incident counts in the month of its first minute, whether excused or not.
        if b["incidents"] - a["incidents"] != sum(month[0] <= start < month[1] for start, _ in parts):
            return f"{a['month']}: {name} added, but the number of incidents does not fit"
        # Kind 3. Maintenance: the new window shares no minute with others, and is excused as far as the allowance goes.
        window = sum(_common(w, month) for w in added)
        if b["excused"] != min(a["excused"] + window, data["allowance"]):
            return f"{a['month']}: {name} added, but the excused minutes do not fit"
        # Kind 3. Availability: the new incident is down time, except for its excused minutes.
        if a["excused"] + window <= data["allowance"] or not window:
            more = sum(_common(part, month) for part in parts)
            both = sum(_common((max(p[0], w[0]), min(p[1], w[1])), month) for p in parts for w in added)
            if b["down"] - a["down"] != more - both:
                return f"{a['month']}: {name} added, but the down time does not fit"
    return None


def _compare_whole_month(months, added, old, new):
    for month, a, b in zip(months, old, new):
        # Kind 3. Incidents: worked out from the reports alone.
        if a["incidents"] != b["incidents"]:
            return "maintenance changed the number of incidents"
        if month[0] == added[0][0]:
            # Kind 3. Availability: with all minutes of a month excused, its service time is 0 and there is none.
            if (b["excused"], b["down"], b["availability"]) != (month[1] - month[0], 0, None):
                return f"{a['month']}: all of it is excused, but the answer does not show it"
        # Kind 3. Maintenance: a higher allowance excuses the same minutes and maybe more; only those can be down no more.
        elif not 0 <= a["down"] - b["down"] <= b["excused"] - a["excused"]:
            return f"{a['month']}: a higher allowance changed the down time in a way that does not fit"
    return None


def _compare_window(name, data, months, window, old, new):
    for month, a, b in zip(months, old, new):
        # Kind 3. Incidents: worked out from the reports alone.
        if a["incidents"] != b["incidents"]:
            return "maintenance changed the number of incidents"
        # Kind 3. Maintenance: announced exactly notice hours before, so valid. It shares no minute with other windows,
        # and is excused as far as the allowance of the month goes.
        size = _common(window, month)
        if b["excused"] != min(a["excused"] + size, data["allowance"]):
            return f"{a['month']}: a window added, but the excused minutes do not fit"
        # Kind 3. Maintenance: the earliest minutes are excused, so a window after the others takes nothing from them.
        last = not any(_common(w, (max(window[0], month[0]), month[1])) for w in _windows(data))
        more = b["excused"] - a["excused"]
        if not size or (last and not more):
            if a != b:
                return f"{a['month']}: a window that excuses nothing here changed the month"
        elif name == "last window":
            if not 0 <= a["down"] - b["down"] <= more:
                return f"{a['month']}: a last window added, but the down time does not fit"
        # Kind 3. Availability: no incident is near the window, so the down time stays, unless the window takes the
        # allowance from later ones, which can only add to it.
        elif b["down"] < a["down"] or (b["down"] > a["down"] and (last or a["excused"] + size <= data["allowance"])):
            return f"{a['month']}: a window without incidents added, but the down time does not fit"
    return None


def _compare_shares(output, changed_output):
    """Kind 3. Availability: with more down time or less service time than before it goes down, not up."""
    old, new = output["months"], changed_output["months"]
    pairs = [(a["availability"], b["availability"], [a], [b]) for a, b in zip(old, new)]
    for a, b, rows, others in [*pairs, (output["overall"], changed_output["overall"], old, new)]:
        if a is None or b is None:
            continue
        down = sum(row["down"] for row in rows)
        more = sum(row["down"] for row in others) - down
        less = sum(row["excused"] for row in others) - sum(row["excused"] for row in rows)
        # Kind 3. Without down time before and after, or without any change of the two times, it stays the same.
        if (down == more == 0 or more == less == 0) and a != b:
            return "an availability changed, but not for the down time or the service time"
        # Kind 3, a lower bound for the fall. No month has more than 31 days.
        if more >= 0 and less >= 0:
            fall = (100_000 * more + max(0, 100_000 - a - 1) * less) // (LONGEST_MONTH * len(rows))
            if a - b < fall:
                return "an availability fell too little for the added down time or the lost service time"
    return None
