"""Properties of an uptime report that follow from spec.md. The kinds are those of the brief."""
import json
import re
from datetime import datetime, timedelta
from functools import lru_cache

ORIGIN = datetime(2000, 1, 1)
LAST = (datetime(2100, 1, 1) - ORIGIN).days * 1440 - 1
WEEK = 7 * 1440


@lru_cache(maxsize=100_000)
def _minute(text):
    return (datetime.strptime(text, "%Y-%m-%d %H:%M") - ORIGIN) // timedelta(minutes=1)


def _text(minute):
    return (ORIGIN + timedelta(minutes=minute)).strftime("%Y-%m-%d %H:%M")


def _index(name):
    """The number of a month, counted from January 2000."""
    return (int(name[:4]) - 2000) * 12 + int(name[5:]) - 1


def _name(index):
    return f"{2000 + index // 12}-{index % 12 + 1:02}"


def _begin(index):
    return (datetime(2000 + index // 12, index % 12 + 1, 1) - ORIGIN).days * 1440


def _edges(data):
    first = _index(data["first_month"])
    return [_begin(first + i) for i in range(data["months"] + 1)]


def _whole(value):
    return type(value) is int and value >= 0


# ---- One output ----

def check(data, output):
    # Kind 1 (Output): exactly the keys shown, one entry per month, whole numbers, null only where it is allowed.
    if type(output) is not dict or set(output) != {"months", "overall"}:
        return "not an object with the keys months and overall"
    rows = output["months"]
    if type(rows) is not list or len(rows) != data["months"]:
        return "not one entry per month"
    for row in rows:
        if type(row) is not dict or set(row) != {"month", "incidents", "excused", "down", "availability"}:
            return "a month does not have the right keys"
        if not all(_whole(row[key]) for key in ("incidents", "excused", "down")):
            return "a count is not a whole number"
        if type(row["month"]) is not str or not re.fullmatch("[0-9]{4}-[0-9]{2}", row["month"]):
            return "a month is not written YYYY-MM"
    shares = [row["availability"] for row in rows]
    # Kind 1 (Availability): a share of the service time, so from 0 to 100000.
    if not all(share is None or _whole(share) and share <= 100_000 for share in [*shares, output["overall"]]):
        return "an availability is not null or a whole number from 0 to 100000"

    # Kind 1 (Output): the months follow each other, from the first month of the report on.
    if [_index(row["month"]) for row in rows] != [_index(data["first_month"]) + i for i in range(len(rows))]:
        return "the months are not those of the report, earliest first"

    edges = _edges(data)
    for row, begin, end in zip(rows, edges, edges[1:]):
        name = row["month"]
        # Kind 1 (Maintenance): at most `allowance` minutes are excused in a month.
        if row["excused"] > data["allowance"]:
            return f"{name}: more is excused than the allowance"
        # Kind 2 (Availability): excused time and down time are separate parts of the month's minutes.
        service = end - begin - row["excused"]
        if row["down"] > service:
            return f"{name}: excused and down time are more than the month has"
        # Kind 1 (Availability): only a month without service time has none, so nearly all of its minutes are excused.
        if row["availability"] is None and row["excused"] < 28 * 1440:
            return f"{name}: no availability, though there is service time"
        # Kind 1 (Availability): rounded down, so never above the share of the service time that is not down. One bound only.
        if row["availability"] is not None and row["availability"] * service > (service - row["down"]) * 100_000:
            return f"{name}: the availability is more than the up time allows"

    # Kind 2 (Maintenance): only minutes that windows cover are excused, so all months together have no more than the windows.
    excused = sum(row["excused"] for row in rows)
    if excused > sum(_minute(w["end"]) - _minute(w["start"]) for w in data["maintenance"]):
        return "more is excused than the windows cover"
    # Kind 1 (Incidents): an incident begins where a report begins, so there are no more of them than reports.
    if sum(row["incidents"] for row in rows) > len(data["reports"]):
        return "more incidents than reports"
    # Kind 2 (Incidents): a bad minute takes a minute of `quorum` reports, and between two stretches at most `join_gap` are added.
    minutes = sum(_minute(r["end"]) - _minute(r["start"]) + 1 for r in data["reports"])
    down = sum(row["down"] for row in rows)
    if down > minutes // data["quorum"] + data["join_gap"] * max(0, len(data["reports"]) - 1):
        return "more down time than the reports can make"

    # Kind 1 (Availability): the overall value is over all months together, so it lies between the lowest and the highest month.
    known = [share for share in shares if share is not None]
    if (output["overall"] is None) != (not known):
        return "overall is null and the months are not, or the other way round"
    if known and not min(known) <= output["overall"] <= max(known):
        return "overall is not between the months"
    # Kind 1 (Availability): rounded down, so never above the share for the totals of the months. One bound only.
    service = edges[-1] - edges[0] - excused
    if known and output["overall"] * service > (service - down) * 100_000:
        return "overall is more than the up time allows"
    return None


# ---- Changed inputs ----

class _Edit:
    """A copy of an input that is being changed. `busy` holds the times near reports or windows, both ends included."""

    def __init__(self, data, rng):
        self.rng, self.data = rng, json.loads(json.dumps(data))
        self.reports, self.windows = self.data["reports"], self.data["maintenance"]
        self.quorum, self.gap, self.least = data["quorum"], data["join_gap"], data["min_length"]
        self.edges, self.lead = _edges(data), data["notice"] * 60
        self.busy = [(_minute(r["start"]), _minute(r["end"])) for r in self.reports]
        self.busy += [(_minute(w["start"]), _minute(w["end"])) for w in self.windows]

    def names(self, number):
        known = sorted({r["probe"] for r in self.reports})
        known = self.rng.sample(known, min(len(known), number))
        while len(known) < number:
            name = "".join(self.rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(self.rng.randint(1, 12)))
            if name not in known:
                known.append(name)
        return known

    def room(self, length, low, high, anchored=False):
        """The start of `length` free minutes from low to high, more than `join_gap` from all that is there, or None."""
        margin, starts, at = self.gap + 1, [], max(0, low)
        high = min(high, LAST)
        for first, last in sorted(self.busy) + [(LAST + WEEK, LAST + WEEK)]:
            latest = min(first - margin, high + 1) - length
            if latest >= at:
                starts.append((at, latest))
            at = max(at, last + margin + 1)
        if anchored:
            anchors = [edge for edge in self.edges if low <= edge <= high]
            for year in {(ORIGIN + timedelta(minutes=edge)).year for edge in self.edges if edge <= LAST}:
                for day in (datetime(year, 3, 8), datetime(year, 11, 1)):
                    day += timedelta(days=(6 - day.weekday()) % 7, hours=2)
                    anchors.append((day - ORIGIN) // timedelta(minutes=1))
            near = [(max(a, m - length + 1), min(b, m - 1)) for a, b in starts for m in anchors]
            starts = [(a, b) for a, b in near if a <= b] or starts
        if not starts:
            return None
        start = self.rng.randint(*self.rng.choice(starts))
        self.busy.append((start, start + length - 1))
        return start

    def report(self, probe, start, end):
        self.reports.append({"probe": probe, "start": _text(start), "end": _text(end)})

    def window(self, start, end, lead):
        self.windows.append({"start": _text(start), "end": _text(end), "announced": _text(start - lead)})

    def stretch(self, start, end, before=0, after=0):
        """`quorum` probes that all report start to end, one of them just that and the others up to before and after more."""
        rng = self.rng
        names = self.names(self.quorum)
        for name in names[1:]:
            self.report(name, start - rng.randint(0, before), end + rng.randint(0, after))
        if end > start and rng.random() < 0.3:
            cut = rng.randint(start, end - 1)
            self.report(names[0], start, cut)
            self.report(names[0], cut + 1, end)
        else:
            self.report(names[0], start, end)

    def space(self, reports):
        return len(self.reports) + reports <= 60


def _pieces(rng, whole, gap):
    """Two pieces with `gap` minutes between them that take `whole` minutes together."""
    one = rng.randint(1, whole - gap - 1)
    return (0, one - 1), (one + gap, whole - 1)


def _added(data, rng):
    """New incidents and windows away from everything else. The name says when they are."""
    edit, incidents, windows = _Edit(data, rng), [], []
    gap, least, need = edit.gap, max(1, edit.least), 2 * edit.quorum + 2
    low, high = edit.edges[0] - 2000, edit.edges[-1] + 2000
    pad = 15
    for kind in rng.sample(["joined", "covered", "apart"], 3):
        if not edit.space(need):
            break
        if kind == "apart":
            sizes = [least + rng.choice([0, 0, rng.randint(0, 9)]) for _ in range(2)]
            start = edit.room(sum(sizes) + gap + 1, low, high, rng.random() < 0.3)
            if start is None:
                continue
            for first, size in ((start, sizes[0]), (start + sizes[0] + gap + 1, sizes[1])):
                edit.stretch(first, first + size - 1)
                incidents.append((first, first + size))
            continue
        whole = max(least, gap + 2) + rng.choice([0, 0, 0, rng.randint(0, 20)])
        start = edit.room(whole + 2 * pad, low, high, rng.random() < 0.4)
        if start is None:
            continue
        start += pad
        (a, b), (c, d) = _pieces(rng, whole, gap)
        edit.stretch(start + a, start + b, before=pad)
        edit.stretch(start + c, start + d, after=pad)
        incidents.append((start, start + whole))
        if kind == "covered" and len(edit.windows) < 30:
            middle = rng.randint(start + 1, start + whole - 1)
            first, end = rng.choice([(start - rng.randint(0, pad), middle), (middle, start + whole + rng.randint(0, pad - 1)),
                                     (start - rng.randint(0, pad), start + whole + rng.randint(0, pad - 1))])
            if first >= edit.lead and end <= LAST:
                edit.window(first, end, edit.lead)
                windows.append((first, end))
    if not incidents:
        return None
    return "added " + json.dumps({"incidents": incidents, "windows": windows}), edit.data


def _same(data, rng):
    """Edits that all have no effect."""
    edit = _Edit(data, rng)
    reports, windows, quorum, least = edit.reports, edit.windows, edit.quorum, edit.least
    low, high = edit.edges[0], edit.edges[-1] - 1

    # Too few probes, one of them twice.
    if quorum > 1 and edit.space(quorum):
        length = max(1, least) + rng.randint(0, 30)
        start = edit.room(length, low, high)
        if start is not None:
            names = edit.names(quorum - 1)
            for name in [*names, names[0]]:
                edit.report(name, start, start + length - 1)
    # An incident that is a minute too short.
    if least > 1 and edit.space(2 * quorum + 2):
        start = edit.room(least - 1, low, high, rng.random() < 0.3)
        if start is not None:
            pieces = _pieces(rng, least - 1, edit.gap) if least - 1 >= edit.gap + 2 else [(0, least - 2)]
            for first, last in pieces:
                edit.stretch(start + first, start + last)
    # An incident and a window outside the months of the report.
    if edit.space(quorum + 1) and rng.random() < 0.4:
        length, year = max(1, least) + rng.randint(0, 60), 366 * 1440
        side = rng.choice([(low - year, low - edit.gap - 2), (high + edit.gap + 2, high + year)])
        start = edit.room(length, *side)
        if start is not None:
            edit.stretch(start, start + length - 1)
            if len(windows) < 30 and start >= edit.lead and start + length <= LAST:
                edit.window(start, start + length, edit.lead)
    # A window announced a minute too late.
    if edit.lead and len(windows) < 30:
        near = rng.choice(edit.busy)[0] if edit.busy and rng.random() < 0.8 else rng.randint(low, high)
        start = max(edit.lead, near - rng.randint(0, 60))
        if start + 200 <= LAST:
            edit.window(start, start + rng.randint(1, 200), edit.lead - 1)
    # A window in two parts, or a part of it once more, with the same notice.
    if windows and len(windows) < 30:
        old = rng.choice(windows)
        start, end = _minute(old["start"]), _minute(old["end"])
        lead = start - _minute(old["announced"])
        if end - start > 1:
            cut = rng.randint(start + 1, end - 1)
            if rng.random() < 0.6:
                old["end"] = _text(cut)
                edit.window(rng.choice([cut, rng.randint(start + 1, cut)]), end, lead)
            else:
                edit.window(*rng.choice([(rng.randint(start, cut - 1), cut), (cut, end)]), lead)
        else:
            windows.append(dict(old))
    # A report in two parts, or a part of it once more.
    for old in rng.sample(reports, min(len(reports), 3)):
        start, end = _minute(old["start"]), _minute(old["end"])
        if not edit.space(1):
            break
        if end > start and rng.random() < 0.7:
            cut = rng.choice([end - 1, rng.randint(start, end - 1)])
            old["end"] = _text(cut)
            edit.report(old["probe"], rng.choice([cut + 1, rng.randint(start, cut + 1)]), end)
        else:
            first = rng.randint(start, end)
            edit.report(old["probe"], first, rng.randint(first, end))
    # Every probe under two names, or new names.
    names = sorted({r["probe"] for r in reports})
    fresh = set()
    while len(fresh) < 2 * len(names):
        name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(2, 12)))
        if name not in names:
            fresh.add(name)
    fresh = sorted(fresh)
    rng.shuffle(fresh)
    one, two = dict(zip(names, fresh)), dict(zip(names, fresh[len(names):]))
    if len(reports) <= 30 and quorum <= 5 and rng.random() < 0.4:
        reports += [{**r, "probe": two[r["probe"]]} for r in reports]
        edit.data["quorum"] = 2 * quorum - 1
    if rng.random() < 0.5:
        for r in reports:
            r["probe"] = one.get(r["probe"], r["probe"])
    if least < 2:
        edit.data["min_length"] = rng.randint(0, 1)
    rng.shuffle(reports)
    rng.shuffle(windows)
    return "same", edit.data


def _months(data, rng):
    """Other months of the same reports and windows."""
    first, months = _index(data["first_month"]), data["months"]
    if months > 1 and rng.random() < 0.6:
        place = rng.randrange(months)
        return f"only {place}", {**data, "first_month": _name(first + place), "months": 1}
    before = rng.randint(0, 1) if first else 0
    after = 1 if first + months < 1200 and months + before < 12 else 0
    if months + before + after > 12 or not before + after:
        return None
    return f"wider {before}", {**data, "first_month": _name(first - before), "months": months + before + after}


def _allowance(data, rng):
    """A lower allowance."""
    total = sum(_minute(w["end"]) - _minute(w["start"]) for w in data["maintenance"])
    most = min(data["allowance"], total)
    return ("lower", {**data, "allowance": rng.randint(0, most - 1)}) if most else None


def _blanket(data, rng):
    """Valid windows over all of one month, and an allowance that is enough for it."""
    place = rng.randrange(data["months"])
    edges, lead = _edges(data), data["notice"] * 60
    begin, end = edges[place], edges[place + 1]
    if begin < lead or end > LAST or len(data["maintenance"]) > 25:
        return None
    windows = [{"start": _text(at), "end": _text(min(end, at + WEEK)), "announced": _text(at - lead)}
               for at in range(begin, end, WEEK)]
    return f"blanket {place}", {**data, "maintenance": data["maintenance"] + windows, "allowance": max(data["allowance"], end - begin)}


def changes(data, rng):
    kind = rng.random()
    other = _months if kind < 0.55 else _allowance if kind < 0.9 else _blanket
    made = [_added(data, rng), _same(data, rng), other(data, rng)]
    return [change for change in made if change]


# ---- Two outputs ----

def _shares(spans, begin, end):
    return sum(max(0, min(b, end) - max(a, begin)) for a, b in spans)


def _not_up(old, new):
    return old is None or new is None or new <= old


def compare(name, data, output, changed, changed_output):
    kind, _, rest = name.partition(" ")
    rows, new_rows = output["months"], changed_output["months"]

    if kind == "same":
        # Kind 3. None of these has an effect:
        # - Input: the order of the lists.
        # - Incidents: a report of the same probe cut in two, or a part of it repeated, as the same minutes are covered.
        # - Incidents: fewer than `quorum` different probes, far from other reports.
        # - Incidents: an incident of `min_length` - 1 minutes, far from other reports, as it is discarded.
        # - Incidents: `min_length` 0 or 1, as every incident has a minute.
        # - Incidents: other names for the probes. Two names for each, as 2n probes are at least 2 * quorum - 1 when n are at least quorum.
        # - Output: incidents and windows outside the months of the report.
        # - Maintenance: a window announced less than `notice` hours before, as if there had been none.
        # - Maintenance: a window cut in two or a part of it repeated, announced as long before, as the same minutes are covered.
        return None if output == changed_output else "a change without effect changed the answer"

    if kind == "only":
        # Kind 3 (Incidents, Availability): incidents don't depend on the months of the report and the allowance is per month,
        # so a month keeps its entry when it is the only one, and the overall value is then that month's.
        if new_rows[0] != rows[int(rest)]:
            return "a month's entry changed when the other months were left out"
        return None if changed_output["overall"] == rows[int(rest)]["availability"] else "overall is not that of the only month"

    if kind == "wider":
        # Kind 3 (Incidents, Maintenance): as above, for months added before or after.
        place = int(rest)
        return None if new_rows[place:place + len(rows)] == rows else "an entry changed when months were added"

    if kind == "lower":
        limit = changed["allowance"]
        for old, new in zip(rows, new_rows):
            # Kind 3 (Maintenance): a lower allowance cuts the excused minutes down to it and leaves a month with fewer alone.
            if new["excused"] != min(limit, old["excused"]):
                return f"{old['month']}: a lower allowance did not limit the excused time"
            # Kind 3 (Incidents): incidents come from the reports alone.
            if new["incidents"] != old["incidents"]:
                return f"{old['month']}: the allowance changed the incidents"
            # Kind 3 (Availability): only minutes no longer excused can become down time.
            if not 0 <= new["down"] - old["down"] <= old["excused"] - new["excused"]:
                return f"{old['month']}: the down time does not fit the lower allowance"
        return None

    if kind == "blanket":
        place = int(rest)
        edges = _edges(data)
        # Kind 3 (Maintenance, Availability): with every minute of a month excused it has no service time, so no down time
        # and no availability.
        new = new_rows[place]
        if new["excused"] != edges[place + 1] - edges[place] or new["down"] or new["availability"] is not None:
            return "a month that is all maintenance still has service time"
        for i, (old, new) in enumerate(zip(rows, new_rows)):
            # Kind 3 (Incidents): incidents come from the reports alone.
            if new["incidents"] != old["incidents"]:
                return f"{old['month']}: maintenance changed the incidents"
            # Kind 3 (Maintenance): the allowance is per month, so the other months lose none of their excused time.
            if i != place and (new["excused"] < old["excused"] or changed["allowance"] == data["allowance"] and new != old):
                return f"{old['month']}: maintenance in another month changed it"
        return None

    # kind == "added"
    effect, edges = json.loads(rest), _edges(data)
    old_windows = [(_minute(w["start"]), _minute(w["end"])) for w in data["maintenance"]]
    for old, new, begin, end in zip(rows, new_rows, edges, edges[1:]):
        month, limit = old["month"], data["allowance"]
        incidents = [span for span in effect["incidents"] if span[0] < end and span[1] > begin]
        windows = [span for span in effect["windows"] if span[0] < end and span[1] > begin]
        # Kind 3 (Output): a month in which nothing was added keeps its entry.
        if not incidents and not windows:
            if new != old:
                return f"{month}: it changed, though nothing was added in it"
            continue
        # Kind 3 (Incidents): stretches of `quorum` probes far from all other reports, with `join_gap` minutes between them, are
        # one new incident, with one minute more two. It has at least `min_length` minutes and counts where it begins, with or without maintenance.
        if new["incidents"] - old["incidents"] != sum(begin <= first < end for first, _ in incidents):
            return f"{month}: the new incidents are not counted"
        # Kind 3 (Maintenance): a window announced exactly `notice` hours before, apart from all others, adds its minutes, up to the allowance.
        extra = _shares(windows, begin, end)
        if new["excused"] != min(limit, old["excused"] + extra):
            return f"{month}: the new window does not add its minutes"
        # Kind 3 (Incidents, Availability): the new incidents add all their minutes in the month, less those the new windows
        # excuse. With the allowance used up before, by windows that are all earlier, a new window excuses nothing.
        added = _shares(incidents, begin, end)
        inside = sum(_shares([(max(a, c), min(b, d))], begin, end) for a, b in incidents for c, d in windows if max(a, c) < min(b, d))
        more = new["down"] - old["down"]
        earlier = all(b <= first for _, b in [w for w in old_windows if w[0] < end and w[1] > begin] for first, _ in windows)
        if old["excused"] + extra <= limit:
            if more != added - inside:
                return f"{month}: the down time did not grow by the new incidents"
        elif old["excused"] == limit and earlier:
            if more != added:
                return f"{month}: a window after the allowance was used up changed the down time"
        elif not added - inside <= more <= added + extra:
            return f"{month}: the down time does not fit the new incidents"
        # Kind 3 (Availability): more down time in the same service time is not a higher availability.
        if new["excused"] == old["excused"] and more >= 0 and not _not_up(old["availability"], new["availability"]):
            return f"{month}: the availability rose with the down time"
    return None
