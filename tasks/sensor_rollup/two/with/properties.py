"""What must hold for every right answer, without knowing the answer. The kinds are those of the brief."""
from itertools import pairwise

LATEST, LARGEST = 2 * 10**9, 10**6
ROW_KEYS = {"label", "readings", "value", "alarm"}


# ---------------------------------------------------------------- one output

def check(data, output):
    """Why `output` can't be right, or None."""
    return _shape(data, output) or next(_facts(data, output), None)


def _shape(data, output):
    # Kind 1. Output: the keys, the types, one entry per interval.
    if type(output) is not dict or set(output) != {"intervals", "summary"}:
        return "not an object with the keys intervals and summary"
    rows = output["intervals"]
    if type(rows) is not list or len(rows) != data["count"]:
        return "not one entry per interval"
    for row in rows:
        if type(row) is not dict or set(row) != ROW_KEYS:
            return "an interval has the wrong keys"
        if type(row["label"]) is not int or type(row["readings"]) is not int or type(row["alarm"]) is not bool:
            return "an interval has a field of the wrong type"
        if row["value"] is not None and type(row["value"]) is not int:
            return "a value is neither an integer nor null"
    if output["summary"] is not None and type(output["summary"]) is not int:
        return "the summary is neither an integer nor null"
    return None


def _facts(data, output):
    rows, width = output["intervals"], data["width"]
    readings = data["readings"]

    # Kind 1. Intervals: they follow each other without gaps, each `width` long, earliest first.
    if any(b["label"] - a["label"] != width for a, b in pairwise(rows)):
        yield "labels are not one width apart"
    # Kind 1. Intervals: a label is the end of an interval, and none ends at or before `start`.
    if any(row["label"] <= data["start"] for row in rows):
        yield "a label is not after start"

    # Kind 1. Interval values: an interval with readings has a value.
    if any(row["readings"] < 0 or row["readings"] and row["value"] is None for row in rows):
        yield "an interval with readings has no value, or a count is negative"
    # Kind 1. Interval values: the median is the value of a reading, and suspect ones are removed.
    known = {r["value"] for r in readings if not r["suspect"]}
    if any(row["value"] is not None and row["value"] not in known for row in rows):
        yield "a value is not that of any reading that is not suspect"
    # Kind 1. Interval values: the median is the value of a reading in that interval, which includes its end only.
    for row in rows:
        if row["readings"] and not any(
            r["value"] == row["value"] and not r["suspect"] and row["label"] - width < r["time"] <= row["label"]
            for r in readings
        ):
            yield "a value is not that of any reading in its interval"

    # Kind 1. Interval values: an interval without readings has no value or that of the interval just before it.
    for before, row in zip([None, *rows], rows):
        if not row["readings"] and row["value"] is not None and (before is None or row["value"] != before["value"]):
            yield "a filled value is not that of the interval before"
    # Kind 1. Interval values: at most `max_fill` intervals in a row are filled.
    run = 0
    for row in rows:
        run = run + 1 if not row["readings"] and row["value"] is not None else 0
        if run > data["max_fill"]:
            yield "more than max_fill intervals in a row are filled"

    # Kind 2. Resent readings, intervals: each time in the intervals counts at most once, and not if all its readings
    # are suspect; it does count if none of them is.
    end = data["start"] + width * data["count"]
    inside = [r for r in readings if data["start"] < r["time"] <= end]
    good, bad = {r["time"] for r in inside if not r["suspect"]}, {r["time"] for r in inside if r["suspect"]}
    if not len(good - bad) <= sum(row["readings"] for row in rows) <= len(good):
        yield "the counts don't add up to the times in the input"

    # Kind 1. Alarm: off before the first interval; it goes on only at a value at or above `alarm_on`.
    # Kind 1. Alarm: it goes off only at a value below `alarm_off`.
    alarm = False
    for row in rows:
        if row["alarm"] and not alarm and (row["value"] is None or row["value"] < data["alarm_on"]):
            yield "the alarm goes on without a value at or above alarm_on"
        if alarm and not row["alarm"] and (row["value"] is None or row["value"] >= data["alarm_off"]):
            yield "the alarm goes off without a value below alarm_off"
        alarm = row["alarm"]

    # Kind 1. Summary: null only without readings, else the value of an interval that has readings.
    measured = [row["value"] for row in rows if row["readings"]]
    summary = output["summary"]
    if (summary is None) != (not measured):
        yield "the summary is null with readings, or not null without"
    if measured:
        if summary not in measured:
            yield "the summary is not the value of an interval with readings"
        # Kind 1. Summary: a lower bound, as the position is rounded up.
        if 100 * sum(value <= summary for value in measured) < data["percentile"] * len(measured):
            yield "too few values are at or below the summary"


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    """[(name, changed input)]. The changed inputs share no list or object with `data`."""
    return [made for make in (_same, _append, _extreme, _settings) if (made := make(data, rng))]


def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    kind, _, detail = name.partition(" ")
    for one, its in (data, output), (changed, changed_output):
        if problem := _shape(one, its):
            return problem
    rule = {"same": _compare_same, "append": _compare_append, "extreme": _compare_extreme, "settings": _compare_settings}
    return next(rule[kind](data, output, changed, changed_output, detail), None)


def _same(data, rng):
    """Moved and stretched in time, values and limits moved, in another order, with readings that must have no effect."""
    start, width, readings = data["start"], data["width"], [dict(r) for r in data["readings"]]

    factor = rng.choice((1, 2, 3))
    stretched = []
    for r in readings:
        time = start + (r["time"] - start) * factor if r["time"] > start else r["time"]
        stretched.append({**r, "time": time, "received": time + r["received"] - r["time"]})
    if width * factor <= 86400 and all(r["received"] <= LATEST for r in stretched):
        readings, width = stretched, width * factor

    first = min([start, *(r["time"] for r in readings)])
    last = max([start, *(r["received"] for r in readings)])
    shift = _clip(rng.choice((-first, rng.randint(-1000, 1000), rng.randint(-10**8, 10**8))), -first, LATEST - last)
    start += shift
    for r in readings:
        r["time"] += shift
        r["received"] += shift

    levels = [data["alarm_on"], data["alarm_off"], *(r["value"] for r in readings)]
    move = _clip(rng.choice((-rng.choice(levels), -rng.choice(levels), rng.randint(-50, 50))),
                 -LARGEST - min(levels), LARGEST - max(levels))
    for r in readings:
        r["value"] += move
    low, high = _clip(min(levels) + move - 7, -LARGEST, LARGEST), _clip(max(levels) + move + 7, -LARGEST, LARGEST)

    def add(time, received, suspect):
        if len(readings) < 200:
            readings.append({"time": time, "received": received, "value": rng.choice((low, high)), "suspect": suspect})

    originals = list(readings)
    used = {r["time"] for r in originals}
    end = start + width * data["count"]
    for time in rng.sample((start, end + 1, start - rng.randint(1, width), end + rng.randint(1, 2 * width)), 3):
        if 0 <= time <= LATEST and time not in used:
            used.add(time)
            add(time, time, False)
    for i in rng.sample(range(data["count"]), min(3, data["count"])):
        time = _free_time(rng, start + i * width, width, used)
        if time is not None:
            used.add(time)
            received = min(LATEST, time + rng.randint(0, 3))
            add(time, received, True)
            if rng.random() < 0.7:
                add(time, rng.randint(time, received), False)
    times = [r["time"] for r in originals]
    for r in rng.sample(originals, min(len(originals), 8)):
        if times.count(r["time"]) == 1 and r["received"] < LATEST and rng.random() < 0.5:
            r["received"] += 1
        older = r["received"] - 1 if r["received"] > r["time"] and rng.random() < 0.6 else r["received"]
        add(r["time"], older, rng.random() < 0.3)
    return "same", {**data, "readings": _reorder(readings, rng), "start": start, "width": width,
                    "alarm_on": data["alarm_on"] + move, "alarm_off": data["alarm_off"] + move}


def _compare_same(data, output, changed, changed_output, _):
    move = changed["alarm_on"] - data["alarm_on"]
    factor = changed["width"] // data["width"]
    for a, b in zip(output["intervals"], changed_output["intervals"]):
        # Kind 3. Intervals: moving or stretching all times from `start` on moves or stretches the labels alike.
        if b["label"] - changed["start"] != factor * (a["label"] - data["start"]):
            yield "a label did not move with the times"
        # Kind 3. Readings are in no particular order. No effect: a reading outside the intervals, a suspect one at a new
        # time and what it replaces, one received before another of the same time, or together with it but later in the list.
        if b["readings"] != a["readings"]:
            yield "a count changed though nothing counts more or less"
        # Kind 3. As above, and moving all values and both limits moves the interval values alike, not the alarm.
        if b["value"] != _moved(a["value"], move):
            yield "a value did not move with the readings"
        if b["alarm"] != a["alarm"]:
            yield "the alarm changed though values and limits moved together"
    # Kind 3. As above: the summary is one of the interval values, so it moves with them.
    if changed_output["summary"] != _moved(output["summary"], move):
        yield "the summary did not move with the readings"


def _append(data, rng):
    """(name, input) with more intervals at the end: some with one reading at or next to a limit, some empty in a row."""
    on, off, width = data["alarm_on"], data["alarm_off"], data["width"]
    values = {"on": on}
    if off < on:
        values["hold"], values["under"] = off, on - 1
    if off > -LARGEST:
        values["off"] = off - 1
    roles = list(values)
    plan = [rng.choice(roles)] if rng.random() < 0.5 else []
    plan += ["on", "hold" if "hold" in values else "on"]
    plan += ["gap"] * (data["max_fill"] + 1)
    plan += [rng.choice(roles) for _ in range(3)]
    plan = plan[:100 - data["count"]]

    old_end = data["start"] + width * data["count"]
    while plan and old_end + width * len(plan) > LATEST:
        plan.pop()
    new_end = old_end + width * len(plan)
    readings = [dict(r) for r in data["readings"] if not old_end < r["time"] <= new_end]
    if not plan or len(readings) + len(plan) > 200:
        return None
    for i, role in enumerate(plan):
        if role != "gap":
            begin = old_end + i * width
            time = rng.choice((begin + width, begin + width, begin + 1, begin + rng.randint(1, width)))
            readings.append({"time": time, "received": min(LATEST, time + rng.randint(0, width)), "value": values[role],
                             "suspect": False})
    return "append " + ",".join(plan), {**data, "readings": _reorder(readings, rng), "count": data["count"] + len(plan)}


def _compare_append(data, output, changed, changed_output, detail):
    # Kind 3. Values are filled from the interval before and the alarm depends on what came before: intervals added at
    # the end change no earlier one, and readings after the last interval had been ignored.
    if changed_output["intervals"][:data["count"]] != output["intervals"]:
        yield "intervals added at the end changed an earlier one"
    alarm = output["intervals"][-1]["alarm"]
    value, empty = None, 0
    for role, row in zip(detail.split(","), changed_output["intervals"][data["count"]:]):
        if role == "gap":
            empty += 1
            # Kind 3. Interval values: of the empty intervals added after one with a reading, `max_fill` are filled.
            if row["readings"] or row["value"] != (value if empty <= data["max_fill"] else None):
                yield "the added empty intervals are not filled up to max_fill"
        else:
            # Kind 3. Intervals: an added interval with one reading, up to its end, has that reading's value.
            value = {"on": data["alarm_on"], "hold": data["alarm_off"], "under": data["alarm_on"] - 1,
                     "off": data["alarm_off"] - 1}[role]
            if row["readings"] != 1 or row["value"] != value:
                yield "an added interval does not have its one reading"
        # Kind 3. Alarm: an added value of `alarm_on` turns it on, one below `alarm_off` turns it off, and one from
        # `alarm_off` up to below `alarm_on`, a filled one or none leaves it as it was.
        alarm = {"on": True, "off": False}.get(role, alarm)
        if row["alarm"] != alarm:
            yield "the alarm is wrong in an added interval"


def _extreme(data, rng):
    """One more reading in some intervals, not above or not below any other. The added ones come last in the list."""
    readings = [dict(r) for r in data["readings"]]
    values, used = [r["value"] for r in readings] or [0], {r["time"] for r in readings}
    low, high = max(-LARGEST, min(values) - 9), min(LARGEST, max(values) + 9)
    for i in rng.sample(range(data["count"]), data["count"]):
        time = _free_time(rng, data["start"] + i * data["width"], data["width"], used)
        if time is not None and len(readings) < 200 and rng.random() < 0.7:
            readings.append({"time": time, "received": min(LATEST, time + rng.randint(0, 5)),
                             "value": rng.choice((low, high)), "suspect": False})
    return ("extreme", {**data, "readings": readings}) if len(readings) > len(data["readings"]) else None


def _compare_extreme(data, output, changed, changed_output, _):
    added = changed["readings"][len(data["readings"]):]
    high = max((r["value"] for r in data["readings"]), default=0)
    for a, b in zip(output["intervals"], changed_output["intervals"]):
        new = [r["value"] for r in added if a["label"] - data["width"] < r["time"] <= a["label"]]
        # Kind 3. Intervals: a reading at a new time counts in the interval it falls in, and in no other.
        if b["label"] != a["label"] or b["readings"] != a["readings"] + len(new):
            yield "an added reading is not counted once in its interval"
        if not new:
            # Kind 3. Interval values: the median depends on the interval's own readings only.
            if a["readings"] and b["value"] != a["value"]:
                yield "a value changed though its interval got no reading"
        elif not a["readings"]:
            # Kind 3. Interval values: the only reading of an interval that was empty gives its value.
            if b["value"] != new[0]:
                yield "the only reading of an interval is not its value"
        else:
            # Kind 3. Interval values: the median is the lower of the two middle values. So a highest reading added to an
            # odd number, or a lowest one added to an even number, leaves it; otherwise it can't move the other way.
            above = new[0] >= high
            if above == (a["readings"] % 2 == 1):
                if b["value"] != a["value"]:
                    yield "a value changed though its median stays"
            elif b["value"] is None or (b["value"] < a["value"] if above else b["value"] > a["value"]):
                yield "a value moved away from the added reading"


def _settings(data, rng):
    """`max_fill` and `percentile` one up or down."""
    fill, percentile = data["max_fill"], data["percentile"]
    fill += 1 if fill == 0 or fill < 100 and rng.random() < 0.5 else -1
    percentile += -1 if percentile == 100 or percentile > 1 and rng.random() < 0.85 else 1
    readings = [dict(r) for r in data["readings"]]
    return "settings", {**data, "readings": readings, "max_fill": fill, "percentile": percentile}


def _compare_settings(data, output, changed, changed_output, _):
    rows, others = output["intervals"], changed_output["intervals"]
    # Kind 3. `max_fill` and `percentile` have no part in labels and counts. A filled interval repeats the value before
    # it, and one without a value leaves the alarm, so the alarm stays too.
    if any(a[key] != b[key] for a, b in zip(rows, others) for key in ("label", "readings", "alarm")):
        yield "max_fill or percentile changed a label, a count or the alarm"
    # Kind 3. Interval values: with a limit one higher, one more interval is filled in each gap that was not filled up.
    less, more = (rows, others) if data["max_fill"] < changed["max_fill"] else (others, rows)
    before = None
    for a, b in zip(less, more):
        if b["value"] != (before if a["value"] is None else a["value"]):
            yield "max_fill one higher does not fill one more interval of each gap"
        before = a["value"]
    # Kind 3. Summary: filled intervals are left out, so `max_fill` has no effect. A percentile that rounds up to the
    # same position gives the same value, and a higher position no lower value.
    n = sum(row["readings"] > 0 for row in rows)
    if n and None not in (output["summary"], changed_output["summary"]):
        (p, small), (q, large) = sorted([(data["percentile"], output["summary"]),
                                         (changed["percentile"], changed_output["summary"])])
        same_position = (p * n + 99) // 100 == (q * n + 99) // 100
        if large < small or same_position and large != small:
            yield "the summary does not follow the percentile"


# ---------------------------------------------------------------- helpers

def _clip(number, low, high):
    return max(low, min(high, number))


def _moved(value, move):
    return None if value is None else value + move


def _free_time(rng, begin, width, used):
    """A second of the interval that no reading has yet, often its last, or None."""
    tries = [begin + width, begin + 1, *(begin + rng.randint(1, width) for _ in range(3))]
    if rng.random() < 0.3:
        tries.reverse()
    return next((time for time in tries if time <= LATEST and time not in used), None)


def _reorder(readings, rng):
    """Another order, but readings with the same `time` and `received` keep theirs."""
    order = rng.sample(range(len(readings)), len(readings))
    places = {}
    for place, i in enumerate(order):
        places.setdefault((readings[i]["time"], readings[i]["received"]), []).append(place)
    result = [None] * len(readings)
    for r in readings:
        result[places[r["time"], r["received"]].pop(0)] = r
    return result
