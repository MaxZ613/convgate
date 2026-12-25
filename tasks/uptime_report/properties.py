"""What must hold for any right answer of uptime_report, without working out incidents or excused time.

Kinds: 1 a fact about the output, 2 a conserved total, 3 how the output follows a change of the input.
"""
import copy
from datetime import datetime, timedelta

ROW = {"month", "incidents", "excused", "down", "availability"}
MINUTE = timedelta(minutes=1)


def parse(text):
    return datetime(int(text[:4]), int(text[5:7]), int(text[8:10]), int(text[11:13]), int(text[14:16]))


def stamp(moment):
    return moment.strftime("%Y-%m-%d %H:%M")


def months_of(data):
    """(name, first moment, first moment after it) of each month of the report."""
    n = int(data["first_month"][:4]) * 12 + int(data["first_month"][5:]) - 1
    starts = [datetime(k // 12, k % 12 + 1, 1) if k < 2100 * 12 else datetime(2100, 1, 1) for k in range(n, n + data["months"] + 1)]
    return [(a.strftime("%Y-%m"), a, b) for a, b in zip(starts, starts[1:])]


def lead(window):
    return (parse(window["start"]) - parse(window["announced"])) // MINUTE


def in_time(data, window):
    return lead(window) >= data["notice"] * 60


def shared(a, b, c, d):
    """How many minutes from a up to b also lie from c up to d."""
    return max(0, (min(b, d) - max(a, c)) // MINUTE)


def is_share(value, service, down):
    # kind 1 (Availability): bounds. It is rounded down, so never above the exact share, and never far below it
    if value is None:
        return service == 0
    if type(value) is not int or not 0 <= value <= 100_000:
        return False
    return value * service <= (service - down) * 100_000 <= (value + 1000) * service


def check(data, output):
    # kind 1 (Output): shape, one entry per month
    if type(output) is not dict or set(output) != {"months", "overall"}:
        return "not an object with the keys months and overall"
    rows, months = output["months"], months_of(data)
    if type(rows) is not list or len(rows) != len(months):
        return "not one entry per month"
    service_sum = down_sum = 0
    for row, (name, begin, end) in zip(rows, months):
        if type(row) is not dict or set(row) != ROW or row["month"] != name:
            return "an entry is not the one of its month"
        if any(type(row[key]) is not int or row[key] < 0 for key in ("incidents", "excused", "down")):
            return "a count is not a whole number from 0"
        length = (end - begin) // MINUTE
        # kind 1 (Maintenance): bounds on the excused minutes: the allowance, and what the windows in time add up to
        windows = sum(shared(parse(w["start"]), parse(w["end"]), begin, end) for w in data["maintenance"] if in_time(data, w))
        if row["excused"] > min(data["allowance"], length, windows):
            return "more excused minutes than allowed or than the windows have"
        # kind 1 (Availability): down time is a part of the service time
        if row["down"] > length - row["excused"]:
            return "more down time than service time"
        # kind 1 (Incidents): each one holds a stretch of its own, which begins with the start of a report
        if row["incidents"] > sum(begin <= parse(report["start"]) < end for report in data["reports"]):
            return "more incidents than reports that begin in the month"
        if not is_share(row["availability"], length - row["excused"], row["down"]):
            return "the availability doesn't fit the down time"
        service_sum, down_sum = service_sum + length - row["excused"], down_sum + row["down"]
    if not is_share(output["overall"], service_sum, down_sum):
        return "the overall availability doesn't fit the months"
    # kind 1 (Availability): over all months it lies between the lowest and the highest month
    known = [row["availability"] for row in rows if row["availability"] is not None]
    if known and output["overall"] is not None and not min(known) <= output["overall"] <= max(known):
        return "the overall availability is not between those of the months"
    return None


# ---- changes ----

def same(data, rng):
    """Many edits at once, none of which has an effect."""
    new = copy.deepcopy(data)
    reports, room = [], 58 - len(data["reports"])
    for report in new["reports"]:
        start, end = parse(report["start"]), parse(report["end"])
        length = (end - start) // MINUTE
        # Incidents: both ends are covered, so a report may be cut in two between any two minutes
        if length and room > 0 and rng.random() < 0.5:
            middle, room = start + rng.randrange(length) * MINUTE, room - 1
            reports.append(report | {"end": stamp(middle)})
            report["start"] = stamp(middle + MINUTE)
        # Incidents: only different probes count, so a second report of a probe within one it has changes nothing
        elif room > 0 and rng.random() < 0.2:
            a, b, room = rng.randint(0, length), rng.randint(0, length), room - 1
            reports.append(report | {"start": stamp(start + min(a, b) * MINUTE), "end": stamp(start + max(a, b) * MINUTE)})
        reports.append(report)
    # Incidents: with one more probe wherever there is a report, one more is needed
    if data["quorum"] < 10 and 2 * len(reports) <= 60 and rng.random() < 0.4 and all(r["probe"] != "newall" for r in reports):
        new["quorum"] += 1
        reports += [report | {"probe": "newall"} for report in reports]
    new["reports"], windows = reports, []
    for window in new["maintenance"]:
        start, end = parse(window["start"]), parse(window["end"])
        early = lead(window)
        if not in_time(data, window):
            # Maintenance: a window announced too late is no window at all
            if rng.random() < 0.6:
                continue
        elif rng.random() < 0.5 and start.year > 2000:
            early += rng.randint(1, 3000)  # Maintenance: more notice than needed changes nothing
        # Maintenance: `end` is not covered, so a window may be cut in two, with as much notice for both
        cuts = [start, end]
        if len(data["maintenance"]) <= 14 and (end - start) // MINUTE > 1 and rng.random() < 0.5:
            cuts.insert(1, start + rng.randrange(1, (end - start) // MINUTE) * MINUTE)
        for a, b in zip(cuts, cuts[1:]):
            windows.append({"start": stamp(a), "end": stamp(b), "announced": stamp(a - early * MINUTE)})
    new["maintenance"] = windows
    rng.shuffle(reports)
    rng.shuffle(windows)
    return new


def free_spot(data, rng, length, taken):
    """The start of a time within the report, so long, that is far from all reports and windows. Or None."""
    months, far = months_of(data), (data["join_gap"] + 2) * MINUTE
    begin, end = months[0][1], months[-1][2]
    spans = taken + [(parse(x["start"]), parse(x["end"])) for x in data["reports"] + data["maintenance"]]
    for _ in range(30):
        start = begin + rng.randrange((end - begin) // MINUTE) * MINUTE
        if rng.random() < 0.3:  # over the end of a month
            start = rng.choice(months)[2] - rng.randint(1, length) * MINUTE
        stop = start + length * MINUTE
        if start > begin + far and stop < datetime(2099, 12, 20) and all(b + far < start or stop + far < a for a, b in spans):
            taken.append((start, stop))
            return start
    return None


def incidents(data, rng):
    """New probes report times far from all others. Their names say what for."""
    new, taken = copy.deepcopy(data), []
    if any(report["probe"].startswith("new") for report in data["reports"]):
        return None
    quorum, gap, least = data["quorum"], data["join_gap"], max(1, data["min_length"])
    kinds = ["one", "joined", "apart"] + ["short"] * (least > 1) + ["few"] * (quorum > 1) + ["handed"] * (least > 1)
    for kind in rng.sample(kinds, len(kinds)):
        # [first, last] of the stretches, in minutes
        second = gap + 1 + max(1, least - gap - 1)  # joined: just long enough together, with the minutes between
        spans = {"one": [(0, least - 1)], "few": [(0, least - 1)], "short": [(0, least - 2)], "joined": [(0, 0), (gap + 1, second - 1)],
                 "apart": [(0, least - 1), (least + gap + 1, 2 * least + gap)],
                 "handed": [(0, (least - 1) // 2), ((least - 1) // 2 + 1, least - 1)]}[kind]
        count = quorum - (kind == "few")
        if len(new["reports"]) + (count + 1) * len(spans) > 60:
            continue
        start = free_spot(data, rng, 2 * least + gap + 2, taken)
        if start is None:
            continue
        for a, b in spans:
            for n in range(count):
                new["reports"].append({"probe": f"new{kind}{chr(97 + n)}", "start": stamp(start + a * MINUTE), "end": stamp(start + b * MINUTE)})
            if kind == "few":  # the same probe once more is not another probe
                new["reports"].append(dict(new["reports"][-1]))
    rng.shuffle(new["reports"])
    return new


def window(data, rng):
    """A new window far from all reports and other windows: just in time, or a minute late."""
    new = copy.deepcopy(data)
    size = rng.choice([1, 1, 2, 60, 600])
    start = free_spot(data, rng, size, [])
    if start is None or len(data["maintenance"]) > 29 or start.year < 2001:
        return None
    late = data["notice"] > 0 and rng.random() < 0.35
    new["maintenance"].append({"start": stamp(start), "end": stamp(start + size * MINUTE),
                               "announced": stamp(start - (data["notice"] * 60 - late) * MINUTE)})
    return new


def allowance(data, rng):
    new = copy.deepcopy(data)
    now = data["allowance"]
    new["allowance"] = rng.choice([0, 0, now // 2, rng.randint(0, 100), min(now + rng.randint(1, 100), 50_000)])
    return new


def covered(data, rng):
    """One month becomes all maintenance."""
    new = copy.deepcopy(data)
    name, begin, end = rng.choice(months_of(data))
    if len(data["maintenance"]) > 24 or begin.year < 2001:
        return None
    new["allowance"] = 50_000
    while begin < end:
        stop = min(end, begin + timedelta(7))
        new["maintenance"].append({"start": stamp(begin), "end": stamp(stop) if stop.year < 2100 else "2099-12-31 23:59",
                                   "announced": stamp(begin - timedelta(hours=data["notice"]))})
        begin = stop
    return new if stop.year < 2100 else None


def months(data, rng):
    """The report begins or ends a month earlier or later."""
    new = copy.deepcopy(data)
    first = int(data["first_month"][:4]) * 12 + int(data["first_month"][5:]) - 1
    last = first + data["months"]
    first, last = rng.choice([(first - 1, last), (first, last + 1), (first + 1, last), (first + 1, last + 1)])
    if not 1 <= last - first <= 12 or not 2000 * 12 <= first or last > 2100 * 12:
        return None
    new["first_month"], new["months"] = f"{first // 12}-{first % 12 + 1:02}", last - first
    return new


def changes(data, rng):
    made = [same, incidents, rng.choice([window, allowance]), rng.choice([window, allowance, allowance, months, covered])]
    made = [(change.__name__, change(data, rng)) for change in dict.fromkeys(made)]
    rng.shuffle(made)
    return [(name, new) for name, new in made if new and new != data]


def compare(name, data, output, changed, changed_output):
    return globals()["compare_" + name](data, output, changed, changed_output)


def compare_same(data, output, changed, changed_output):
    # kind 3: no edit made may have an effect; the rules are named in same()
    return None if output == changed_output else "a change without effect changed the answer"


def compare_incidents(data, output, changed, changed_output):
    # What the new reports add, by the kind in their name. Stretches of `quorum` probes, just `min_length` long: one
    # incident. Two of them with one minute more than `join_gap` between: two. Two with `join_gap` minutes between, and
    # just long enough together: one, from the first minute to the last. Handed on from minute to minute: one stretch.
    # A minute too short, or a probe too few: nothing
    spans = {}
    for report in changed["reports"]:
        if report["probe"].startswith("new") and report["probe"].endswith("a"):
            spans.setdefault(report["probe"][3:-1], set()).add((parse(report["start"]), parse(report["end"]) + MINUTE))
    new = []
    for kind, found in spans.items():
        if kind in ("one", "apart"):
            new += found
        elif kind in ("joined", "handed"):
            new.append((min(a for a, _ in found), max(b for _, b in found)))
    for row, after, (_, begin, end) in zip(output["months"], changed_output["months"], months_of(data)):
        # kind 3 (Maintenance): the excused minutes come from the windows alone
        if row["excused"] != after["excused"]:
            return "new reports changed the excused minutes"
        # kind 3 (Incidents, Output): each new incident counts in the month of its first minute
        if after["incidents"] - row["incidents"] != sum(begin <= a < end for a, _ in new):
            return "new incidents are not counted as the spec says"
        # kind 3 (Incidents, Availability): and is down time in the months it lies in, as no window is near
        if after["down"] - row["down"] != sum(shared(a, b, begin, end) for a, b in new):
            return "new incidents don't add their down time"
    return None


def compare_window(data, output, changed, changed_output):
    added = changed["maintenance"][-1]
    # kind 3 (Maintenance): a window announced a minute too late has no effect
    if not in_time(changed, added):
        return None if output == changed_output else "a window announced too late has an effect"
    for row, after, (_, begin, end) in zip(output["months"], changed_output["months"], months_of(data)):
        size = shared(parse(added["start"]), parse(added["end"]), begin, end)
        # kind 3 (Maintenance): one announced just in time adds its minutes, up to the allowance
        if after["excused"] != min(data["allowance"], row["excused"] + size):
            return "a new window didn't add its minutes to the excused ones"
        # kind 3 (Incidents): incidents come from the reports alone
        if after["incidents"] != row["incidents"]:
            return "a new window changed the incidents"
        # kind 3 (Maintenance): it is far from all incidents, so it can only take allowance away from others
        if not 0 <= after["down"] - row["down"] <= row["excused"] + size - after["excused"]:
            return "a new window without incidents changed the down time"
    return None


def compare_allowance(data, output, changed, changed_output):
    low, high = (output, changed_output) if data["allowance"] < changed["allowance"] else (changed_output, output)
    least = min(data["allowance"], changed["allowance"])
    for a, b in zip(low["months"], high["months"]):
        # kind 3 (Maintenance): a lower allowance cuts the excused minutes at just that
        if a["excused"] != min(least, b["excused"]):
            return "another allowance didn't just cut the excused minutes"
        # kind 3 (Incidents): incidents come from the reports alone
        if a["incidents"] != b["incidents"]:
            return "another allowance changed the incidents"
        # kind 3 (Availability): minutes no longer excused can be down time, but no others
        if not 0 <= a["down"] - b["down"] <= b["excused"] - a["excused"]:
            return "another allowance changed the down time by more than the excused minutes"
    return None


def compare_covered(data, output, changed, changed_output):
    first = parse(changed["maintenance"][len(data["maintenance"])]["start"]).strftime("%Y-%m")
    for row, after in zip(output["months"], changed_output["months"]):
        if row["incidents"] != after["incidents"]:
            return "new windows changed the incidents"
        # kind 3 (Availability): a month that is all maintenance has no service time, so no availability
        if after["month"] == first and (after["down"] or after["availability"] is not None):
            return "a month that is all maintenance has down time or an availability"
        # kind 3 (Maintenance): more maintenance and more allowance never add down time
        if after["down"] > row["down"] or after["excused"] < row["excused"]:
            return "more maintenance led to more down time"
    return None


def compare_months(data, output, changed, changed_output):
    # kind 3 (Incidents): they are worked out over all time, so a month is the same in whatever report it is
    before = {row["month"]: row for row in output["months"]}
    if any(before.get(row["month"], row) != row for row in changed_output["months"]):
        return "a month is not the same in a report on other months"
    return None
