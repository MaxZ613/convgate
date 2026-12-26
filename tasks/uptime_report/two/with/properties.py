"""Properties of a right answer to uptime_report. Kinds: 1 facts about the output, 2 conserved totals, 3 known changes."""
import copy
import json
import re
from datetime import datetime, timedelta

ORIGIN = datetime(2000, 1, 1)
END = (datetime(2099, 12, 31) - ORIGIN).days * 1440 + 1440
WEEK = 7 * 1440
ROW = {"month", "incidents", "excused", "down", "availability"}


def _minute(text):
    return (datetime.strptime(text, "%Y-%m-%d %H:%M") - ORIGIN) // timedelta(minutes=1)


def _text(minute):
    return (ORIGIN + timedelta(minutes=minute)).strftime("%Y-%m-%d %H:%M")


def _month_number(text):
    return int(text[:4]) * 12 + int(text[5:]) - 1


def _month_text(number):
    return f"{number // 12}-{number % 12 + 1:02}"


def _span(number):
    """The first minute of a month and the first after it."""
    return tuple((datetime(n // 12, n % 12 + 1, 1) - ORIGIN).days * 1440 for n in (number, number + 1))


def _spans(data):
    first = _month_number(data["first_month"])
    return [_span(number) for number in range(first, first + data["months"])]


def _shared(a, b, c, d):
    """How many minutes [a, b) and [c, d) share."""
    return max(0, min(b, d) - max(a, c))


# ---------------------------------------------------------------- one output

def check(data, output):
    # Kind 1. Output: exactly the keys shown, one entry per month of the report, whole numbers or null.
    if type(output) is not dict or set(output) != {"months", "overall"}:
        return "not an object with the keys months and overall"
    rows, overall = output["months"], output["overall"]
    if type(rows) is not list or len(rows) != data["months"]:
        return "not one entry per month"
    for row in rows:
        if type(row) is not dict or set(row) != ROW:
            return "a month does not have exactly the five keys"
        if any(type(row[key]) is not int or row[key] < 0 for key in ("incidents", "excused", "down")):
            return "a count is not a whole number from 0"
        if type(row["month"]) is not str or not re.fullmatch("20[0-9]{2}-(0[1-9]|1[0-2])", row["month"]):
            return "a month is not written YYYY-MM"
    for value in [overall, *(row["availability"] for row in rows)]:
        # Kind 1. Availability: a share of the service time, in thousandths of a percent.
        if value is not None and (type(value) is not int or not 0 <= value <= 100_000):
            return "an availability is not null or a whole number from 0 to 100000"

    # Kind 1. Output: earliest month first, and the report starts with first_month.
    names = [row["month"] for row in rows]
    if names[0] != data["first_month"] or any(a >= b for a, b in zip(names, names[1:])):
        return "the months are not in order from first_month"

    starts = [_minute(report["start"]) for report in data["reports"]]
    windows = [(_minute(window["start"]), _minute(window["end"])) for window in data["maintenance"]]
    service_sum = down_sum = 0
    for row, (first, last) in zip(rows, _spans(data)):
        name, size, value = row["month"], last - first, row["availability"]
        # Kind 1. Maintenance: at most `allowance` minutes are excused, and only minutes that windows cover.
        if row["excused"] > min(data["allowance"], sum(_shared(a, b, first, last) for a, b in windows)):
            return f"{name}: more is excused than the allowance or the windows give"
        # Kind 1. Availability: down time is part of the service time, which is the month without the excused minutes.
        if row["excused"] + row["down"] > size:
            return f"{name}: more minutes than the month has"
        # Kind 1. Incidents: the first minute of an incident is the first minute of some report.
        if row["incidents"] > sum(first <= start < last for start in starts):
            return f"{name}: more incidents than reports that start in the month"
        service = size - row["excused"]
        service_sum, down_sum = service_sum + service, down_sum + row["down"]
        if reason := _share(value, service, row["down"], 1):
            return f"{name}: {reason}"
    if reason := _share(overall, service_sum, down_sum, len(rows)):
        return f"overall: {reason}"

    # Kind 1. Availability: overall takes all months together, so it lies between the lowest and the highest month.
    values = [row["availability"] for row in rows if row["availability"] is not None]
    if values and (overall is None or not min(values) <= overall <= max(values)):
        return "overall is not between the lowest and the highest month"
    return None


def _share(value, service, down, months):
    if value is None:
        # Kind 1. Availability: it is missing only if there is no service time.
        return "no availability, though there is service time" if service else None
    # Kind 1. Availability: rounded down, so it never stands for more time than the service was up.
    if value * service > (service - down) * 100_000:
        return "the availability is higher than the down time allows"
    # Kind 2. Availability: service time is up time plus down time. Two minutes a month are left open for the rounding.
    if value * service + (down + 2 * months) * 100_000 < service * 100_000:
        return "up time and down time do not add up to the service time"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    last = rng.choices([_other_months, _other_allowance, _month_excused, _looser], [35, 25, 20, 20])[0]
    made = [change(data, rng) for change in (_add_incidents, _add_maintenance, _add_nothing, last)]
    return [change for change in made if change]


class _Room:
    """The time that is free of reports, with more than join_gap minutes to each of them, and free of windows."""

    def __init__(self, data, rng):
        self.rng, self.data = rng, data
        self.gap, self.quorum = data["join_gap"], data["quorum"]
        self.enough = max(1, data["min_length"])
        self.spans = _spans(data)
        self.first, self.last = self.spans[0][0], self.spans[-1][1]
        self.taken = [(_minute(w["start"]), _minute(w["end"])) for w in data["maintenance"]]
        for report in data["reports"]:
            self.take(_minute(report["start"]), _minute(report["end"]) + 1)

    def take(self, start, stop):
        self.taken.append((start - self.gap - 1, stop + self.gap + 1))

    def free(self, start, stop):
        return start >= 0 and stop < END and not any(_shared(start, stop, a, b) for a, b in self.taken)

    def find(self, size, low, high):
        """The start of a free range of this size from low up to high, or None."""
        gaps, at = [], low
        for a, b in sorted(self.taken) + [(high, high)]:
            a = min(a, high)
            if a - at >= size:
                gaps.append((at, a - size))
            at = max(at, b)
        gaps = [(a, b) for a, b in gaps if self.free(a, a + size) and self.free(b, b + size)]
        if not gaps:
            return None
        a, b = self.rng.choice(gaps)
        return self.rng.choice([a, b, self.rng.randint(a, b)])

    def outage(self, reports, start, stop):
        """Adds `quorum` probes that all report exactly start up to stop."""
        for probe in self.probes(self.quorum):
            reports.append(_report(probe, start, stop - 1))

    def probes(self, number):
        names = sorted({report["probe"] for report in self.data["reports"]})
        self.rng.shuffle(names)
        return (names + [name for name in ("p" + letter for letter in "abcdefghijkl") if name not in names])[:number]


def _report(probe, first, last):
    return {"probe": probe, "start": _text(first), "end": _text(last)}


def _window(start, stop, lead):
    return {"start": _text(start), "end": _text(stop), "announced": _text(start - lead)}


def _add_incidents(data, rng):
    """New incidents, each more than join_gap minutes from every report and outside every window."""
    room, changed, added = _Room(data, rng), copy.deepcopy(data), []
    reports, gap, enough = changed["reports"], room.gap, room.enough
    kinds = ["joined", "one", "edge", "apart"]
    if rng.random() < 0.5:
        rng.shuffle(kinds)
    for kind in kinds:
        if kind == "joined":
            both = max(2, enough - gap)
            one = rng.randint(1, both - 1)
            pieces = [(0, one), (one + gap, both + gap)]
        elif kind == "apart":
            pieces = [(0, enough), (enough + gap + 1, 2 * enough + gap + 1)]
        else:
            size = enough + (rng.choice([0, 0, 1, 30]) if kind == "one" else rng.randint(1, 60))
            pieces = [(0, size)]
        size = pieces[-1][1]
        if len(reports) + room.quorum * len(pieces) > 60:
            continue
        if kind == "edge":
            edge = rng.choice([room.first, room.last, *(a for a, _ in room.spans)])
            start = edge - rng.randint(1, size - 1)
            if not room.free(start, start + size):
                continue
        else:
            start = room.find(size, room.first, room.last)
            if start is None:
                continue
        for a, b in pieces:
            room.outage(reports, start + a, start + b)
        room.take(start, start + size)
        added += [(start + a, start + b) for a, b in pieces] if kind == "apart" else [(start, start + size)]
    return ("incidents added " + json.dumps(added), changed) if added else None


def _add_maintenance(data, rng):
    """Valid windows, each later than every other window of its month, most of them on a new incident."""
    room, changed, added = _Room(data, rng), copy.deepcopy(data), []
    lead, used = data["notice"] * 60, set()
    windows = [(_minute(w["start"]), _minute(w["end"])) for w in data["maintenance"]]
    for k in rng.sample(range(len(room.spans)), len(room.spans))[:4]:
        if k in used or len(changed["maintenance"]) >= 30:
            continue
        first, last = room.spans[k]
        low = max([first, *(b for a, b in windows if _shared(a, b, first, last))])
        size = room.enough + rng.choice([0, 1, rng.randint(0, 60)])
        a, b = sorted(rng.sample(range(size + 1), 2))
        before, after = rng.randint(0, 40), rng.randint(0, 40)
        start, stop = rng.choice([(0, size), (a, b), (a, b), (0, b), (a, size), (-before, b), (a, size + after)])
        outage = (0, size)
        if len(changed["reports"]) + room.quorum > 60 or rng.random() < 0.1:
            start, stop, outage = 0, rng.randint(1, 600), None
        left, right = min(0, start), max(stop, size if outage else 0)
        at = None
        if rng.random() < 0.3 and right - left > 1:  # over the end of the month
            free = k + 1 == len(room.spans) or (
                k + 1 not in used and not any(_shared(a, b, *room.spans[k + 1]) for a, b in windows))
            place = last - rng.randint(1, right - left - 1)
            if free and place >= low and room.free(place, place + right - left):
                at = place
        crossing = at is not None
        if at is None:
            at = room.find(right - left, low, last)
        if at is None or at - left + start < lead:
            continue
        used |= {k, k + 1} if crossing else {k}
        at -= left
        if outage:
            room.outage(changed["reports"], at, at + size)
            outage = (at, at + size)
        changed["maintenance"].append(_window(at + start, at + stop, lead))
        room.take(at + left, at + right)
        added.append(((at + start, at + stop), outage))
    return ("maintenance added " + json.dumps(added), changed) if added else None


def _add_nothing(data, rng):
    """Items that change nothing, and another order of both lists."""
    room, changed = _Room(data, rng), copy.deepcopy(data)
    reports, windows, enough = changed["reports"], changed["maintenance"], room.enough

    # Late windows count as no maintenance.
    lead = data["notice"] * 60 - 1
    for _ in range(2 if lead >= 0 else 0):
        size = rng.choice([rng.randint(1, 600), rng.randint(1, WEEK)])
        around = [_minute(report["start"]) for report in data["reports"]] + [room.first]
        start = rng.choice([rng.choice(around) - rng.randint(0, size - 1), rng.randint(room.first, room.last)])
        if lead <= start and start + size < END and len(windows) < 28:
            windows.append(_window(start, start + size, lead))
    # Part of a window again, announced as long before its own start.
    if data["maintenance"] and len(windows) < 30:
        window = rng.choice(data["maintenance"])
        start, stop = _minute(window["start"]), _minute(window["end"])
        a, b = sorted(rng.sample(range(start, stop + 1), 2))
        windows.append(_window(*rng.choice([(a, b), (start, stop)]), start - _minute(window["announced"])))
    # Incidents shorter than min_length are discarded.
    if data["min_length"] >= 2 and len(reports) + room.quorum <= 60:
        start = room.find(enough - 1, room.first, room.last)
        if start is not None:
            room.outage(reports, start, start + enough - 1)
            room.take(start, start + enough - 1)
    # Fewer than quorum different probes, one of them twice.
    if room.quorum >= 2 and len(reports) + room.quorum <= 60:
        size = enough + rng.randint(0, 60)
        start = room.find(size, room.first, room.last)
        if start is not None:
            probes = room.probes(room.quorum - 1)
            reports += [_report(probe, start, start + size - 1) for probe in [*probes, probes[0]]]
            room.take(start, start + size)
    # An incident that ends just before the report or starts just after it.
    start = rng.choice([room.first - enough, room.last])
    if len(reports) + room.quorum <= 60 and room.free(start, start + enough):
        room.outage(reports, start, start + enough)
    # Part of a report again, and a report in two parts, for the same probe.
    if data["reports"]:
        for again in (True, False):
            place = rng.randrange(len(data["reports"]))
            probe, first, last = (data["reports"][place][key] for key in ("probe", "start", "end"))
            first, last = _minute(first), _minute(last)
            if len(reports) >= 60:
                break
            if again:
                a, b = sorted((rng.randint(first, last), rng.randint(first, last)))
                reports.append(_report(probe, *rng.choice([(a, b), (first, last)])))
            elif last > first:
                middle = rng.randint(first, last - 1)
                reports[place] = _report(probe, first, middle)
                reports.append(_report(probe, middle + 1, last))
    rng.shuffle(reports)
    rng.shuffle(windows)
    return ("nothing added", changed) if changed != data else None


def _other_months(data, rng):
    """The same reports and windows, with other months in the report. At least one month is in both."""
    first, months = _month_number(data["first_month"]), data["months"]
    a = rng.randint(max(2000 * 12, first - 1), first + months - 1)
    b = rng.randint(max(a, first), min(2100 * 12 - 1, first + months, a + 11))
    if (a, b) == (first, first + months - 1):
        return None
    return "other months", {**copy.deepcopy(data), "first_month": _month_text(a), "months": b - a + 1}


def _other_allowance(data, rng):
    allowance = data["allowance"]
    new = rng.choice([0, max(0, allowance - 1), allowance + 1, rng.randint(0, allowance), rng.randint(0, 300), 50_000])
    if not data["maintenance"] or new == allowance or new > 50_000:
        return None
    return "other allowance", {**copy.deepcopy(data), "allowance": new}


def _month_excused(data, rng):
    """Valid windows over every minute of one month, and the highest allowance."""
    k, changed = rng.randrange(data["months"]), copy.deepcopy(data)
    start, last = _spans(data)[k]
    if len(data["maintenance"]) > 25 or start < data["notice"] * 60 or last >= END:
        return None
    while start < last:
        stop = min(last, start + WEEK)
        changed["maintenance"].append(_window(start, stop, data["notice"] * 60))
        start = stop
    changed["allowance"] = 50_000
    return f"month excused {k}", changed


def _looser(data, rng):
    changed = copy.deepcopy(data)
    changed["quorum"] = max(1, data["quorum"] - rng.randint(0, 1))
    changed["join_gap"] = min(1440, data["join_gap"] + rng.choice([0, 1, 10]))
    changed["min_length"] = max(0, data["min_length"] - rng.choice([0, 1, 10, 1440]))
    return ("looser limits", changed) if changed != data else None


# ---------------------------------------------------------------- two outputs

def compare(name, data, output, changed, changed_output):
    old, new = output["months"], changed_output["months"]
    if name == "other months":
        # Kind 3. Incidents are worked out over all time, and allowance is per month: a month's entry does not depend on
        # which other months are in the report.
        entries = {row["month"]: row for row in old}
        shared = [row for row in new if row["month"] in entries]
        both = min(_month_number(d["first_month"]) + d["months"] for d in (data, changed)) - max(
            _month_number(d["first_month"]) for d in (data, changed))
        if len(shared) != both or any(row != entries[row["month"]] for row in shared):
            return "a month's entry changed with the other months of the report"
        # Kind 3. Availability: overall uses the same formula, so a report cut to one month has that month's.
        if len(new) == 1 and changed_output["overall"] != new[0]["availability"]:
            return "the overall availability of a single month is not the month's"
        return None

    # Kind 3. Output: the entries are for the months of the report, which stay the same.
    if [row["month"] for row in old] != [row["month"] for row in new]:
        return "the months changed"
    for a, b in zip(old, new):
        # Kind 3. Availability: it depends on service time and down time only, and more down time never raises it.
        if a["excused"] == b["excused"] and None not in (a["availability"], b["availability"]):
            if a["down"] == b["down"] and a["availability"] != b["availability"]:
                return f"{a['month']}: another availability for the same times"
            if (b["down"] - a["down"]) * (b["availability"] - a["availability"]) > 0:
                return f"{a['month']}: more down time and a higher availability"

    if name == "nothing added":
        # Kind 3. No effect: the order of the lists; a late window; a minute that a window or the same probe already
        # covers; an incident that is too short, has too few different probes or lies outside the months.
        return None if output == changed_output else "the answer changed, though nothing that counts was added"
    if name.startswith("incidents added "):
        return _compare_incidents(json.loads(name[len("incidents added "):]), data, old, new)
    if name.startswith("maintenance added "):
        return _compare_maintenance(json.loads(name[len("maintenance added "):]), data, old, new)
    if name == "other allowance":
        return _compare_allowance(changed["allowance"], data, old, new)
    if name.startswith("month excused "):
        return _compare_month_excused(int(name.split()[-1]), data, old, new)
    if name == "looser limits":
        for a, b in zip(old, new):
            # Kind 3. Maintenance: excused minutes do not depend on incidents.
            if a["excused"] != b["excused"]:
                return f"{a['month']}: the excused minutes changed with the limits for incidents"
            # Kind 3. Incidents: with a lower quorum or min_length or a higher join_gap, no down minute is lost.
            if b["down"] < a["down"]:
                return f"{a['month']}: less down time with looser limits"
            # Kind 3. Incidents: a lower min_length alone discards fewer of the same incidents.
            same = all(data[key] == changed[key] for key in ("quorum", "join_gap"))
            if same and b["incidents"] < a["incidents"]:
                return f"{a['month']}: fewer incidents with a lower min_length"
    return None


def _compare_incidents(added, data, old, new):
    for a, b, (first, last) in zip(old, new, _spans(data)):
        # Kind 3. Incidents: a new one counts in the month of its first minute, stretches with join_gap or fewer minutes
        # between them as one, and those further apart as two.
        if b["incidents"] - a["incidents"] != sum(first <= start < last for start, _ in added):
            return f"{a['month']}: the number of incidents did not change by the added ones"
        # Kind 3. Incidents: all minutes of a new one are down, both ends and the minutes between stretches included.
        if b["down"] - a["down"] != sum(_shared(start, stop, first, last) for start, stop in added):
            return f"{a['month']}: the down time did not change by the added incidents"
        # Kind 3. Maintenance: excused minutes do not depend on incidents.
        if b["excused"] != a["excused"]:
            return f"{a['month']}: the excused minutes changed with the incidents"
    return None


def _compare_maintenance(added, data, old, new):
    for a, b, (first, last) in zip(old, new, _spans(data)):
        incidents, excused, down = 0, 0, 0
        for (start, stop), outage in added:
            more = min(_shared(start, stop, first, last), data["allowance"] - a["excused"])
            excused += more
            if outage:
                incidents += first <= outage[0] < last
                down += _shared(*outage, first, last)
                begin = max(start, first)
                down -= _shared(*outage, begin, begin + more)
        # Kind 3. Incidents are worked out from the reports alone: a window on a new one does not shorten or split it.
        if b["incidents"] - a["incidents"] != incidents:
            return f"{a['month']}: the number of incidents did not change by the added ones"
        # Kind 3. Maintenance: a window announced exactly `notice` hours before adds its minutes, `end` not included, as
        # far as the allowance has room.
        if b["excused"] - a["excused"] != excused:
            return f"{a['month']}: the excused minutes did not change by the added windows"
        # Kind 3. Maintenance: the earliest minutes are excused, so later windows leave the others as they were; the new
        # incident is down except where it is newly excused.
        if b["down"] - a["down"] != down:
            return f"{a['month']}: the down time did not change by the added incidents and windows"
    return None


def _compare_allowance(allowance, data, old, new):
    for a, b in zip(old, new):
        # Kind 3. Incidents are worked out from the reports alone.
        if a["incidents"] != b["incidents"]:
            return f"{a['month']}: the number of incidents changed with the allowance"
        # Kind 3. Maintenance: a lower allowance cuts the excused minutes to it; a higher one adds some only where the
        # old one was used up.
        low, high = sorted((a, b), key=lambda row: row["excused"])
        if allowance < data["allowance"] and b["excused"] != min(a["excused"], allowance):
            return f"{a['month']}: the excused minutes are not cut to the lower allowance"
        if allowance > data["allowance"] and (
                b["excused"] < a["excused"] or a["excused"] < data["allowance"] and b["excused"] != a["excused"]):
            return f"{a['month']}: the excused minutes do not fit the higher allowance"
        # Kind 3. Availability: a minute that is no longer excused is at most one more minute of down time.
        if not 0 <= low["down"] - high["down"] <= high["excused"] - low["excused"]:
            return f"{a['month']}: the down time does not fit the change of the excused minutes"
    return None


def _compare_month_excused(place, data, old, new):
    for k, (a, b, (first, last)) in enumerate(zip(old, new, _spans(data))):
        # Kind 3. Incidents are worked out from the reports alone.
        if a["incidents"] != b["incidents"]:
            return f"{a['month']}: the number of incidents changed with the maintenance"
        # Kind 3. Availability: with every minute of a month newly excused there is no service time, no down time and no
        # availability.
        if k == place and (b["excused"], b["down"], b["availability"]) != (last - first, 0, None):
            return f"{a['month']}: service time is left in a month that is all excused"
        # Kind 3. Maintenance: more windows and a higher allowance never excuse less, nor make more down time.
        if b["excused"] < a["excused"] or b["down"] > a["down"]:
            return f"{a['month']}: less is excused with more maintenance"
    return None
