"""What must hold for any right answer to sensor_rollup, without knowing the answer."""

LATEST, LARGEST = 2 * 10**9, 10**6
KEYS = {"label", "readings", "value", "alarm"}


def check(data, output):
    # Kind 1 (shape): the keys, types and number of intervals.
    if type(output) is not dict or output.keys() != {"intervals", "summary"}:
        return "not an object with the keys intervals and summary"
    rows, summary = output["intervals"], output["summary"]
    if type(rows) is not list or len(rows) != data["count"]:
        return "not `count` intervals"
    for i, row in enumerate(rows):
        if (type(row) is not dict or row.keys() != KEYS or type(row["label"]) is not int or type(row["readings"]) is not int
                or type(row["alarm"]) is not bool or not (row["value"] is None or type(row["value"]) is int)):
            return f"interval {i}: wrong keys or types"
    # Kind 1 (order, bound): labels are `width` apart, and an interval ends after `start`.
    if any(b["label"] - a["label"] != data["width"] for a, b in zip(rows, rows[1:])):
        return "the labels are not `width` apart"
    if rows[0]["label"] <= data["start"]:
        return "the first interval ends at or before `start`"

    end = data["start"] + data["count"] * data["width"]
    inside = [reading for reading in data["readings"] if data["start"] < reading["time"] <= end and not reading["suspect"]]
    counted, names = sum(row["readings"] for row in rows), {reading["value"] for reading in inside}
    # Kind 1 (bound): at most one reading per time is used, no suspect one and none outside the intervals.
    if min(row["readings"] for row in rows) < 0 or counted > len({reading["time"] for reading in inside}):
        return "more readings than there are to count"
    # Kind 2: if no time occurs twice, every reading that is not suspect and not outside is in one interval. Not used for a
    # single interval, as it would give its number of readings away.
    if (len(rows) > 1 and len({reading["time"] for reading in data["readings"]}) == len(data["readings"])
            and counted != len(inside)):
        return "the numbers of readings don't add up"
    run, before, alarm = 0, None, False
    for i, row in enumerate(rows):
        value = row["value"]
        if row["readings"]:
            run = 0
            # Kind 1 (names): a median that is the lower middle value is one of the values read.
            if value not in names:
                return f"interval {i}: the value was never read"
        elif value is not None:
            run += 1
            # Kind 1 (bound): at most `max_fill` intervals in a row are filled.
            if run > data["max_fill"]:
                return f"interval {i}: more than `max_fill` filled in a row"
            # Kind 1 (relation inside the output): a filled interval repeats the one before it, so there must be one.
            if value != before:
                return f"interval {i}: filled with another value than the one before"
        # Kind 1 (bounds): only a value at or above `alarm_on` can turn the alarm on, only one below `alarm_off` turns it off.
        if row["alarm"] and not alarm and (value is None or value < data["alarm_on"]):
            return f"interval {i}: the alarm turned on below `alarm_on`"
        if alarm and not row["alarm"] and (value is None or value >= data["alarm_off"]):
            return f"interval {i}: the alarm turned off, but not below `alarm_off`"
        before, alarm = value, row["alarm"]
    if summary is not None:
        # Kind 1 (names): the summary is the value of an interval with readings.
        measured = [row["value"] for row in rows if row["readings"]]
        if type(summary) is not int or summary not in measured:
            return "the summary is not the value of an interval with readings"
        # Kind 1 (bound): its position is rounded up, so at least `percentile` percent of the values are not above it.
        if 100 * sum(value <= summary for value in measured) < data["percentile"] * len(measured):
            return "the summary is too low"
    return None


def changes(data, rng):
    made = [("same", _same(data, rng)), ("corrected", _corrected(data, rng)), ("tail", _tail(data, rng))]
    return [(name, changed) for name, changed in made if changed and _fits(changed)]


def _fits(data):
    return (len(data["readings"]) <= 200 and 1 <= data["width"] <= 86400 and data["count"] <= 100
            and 0 <= data["start"] <= LATEST and data["alarm_off"] >= -LARGEST and data["alarm_on"] <= LARGEST
            and all(0 <= r["time"] <= r["received"] <= LATEST and abs(r["value"]) <= LARGEST for r in data["readings"]))


def _same(data, rng):
    """Another origin and unit of time, all values moved, and readings that must not count."""
    stretch = rng.choice([1, 2, 3]) if data["width"] <= 28800 and data["start"] < 5 * 10**8 else 1
    start, width = rng.randint(3, 5000), data["width"] * stretch
    more, end = rng.choice([-7, -1, 2, 10]), start + width * data["count"]
    early = {reading["time"]: rng.randrange(stretch) for reading in data["readings"]}

    def at(time):
        return start + (time - data["start"]) * stretch - early[time]

    lowest = min([at(reading["time"]) for reading in data["readings"]], default=start)
    if lowest < 0:
        start, end = start - lowest, end - lowest
    readings = []
    for reading in data["readings"]:
        time = at(reading["time"])
        readings.append({"time": time, "received": time + 1 + reading["received"] - reading["time"],
                         "value": reading["value"] + more, "suspect": reading["suspect"]})
    order = list(range(len(readings)))
    rng.shuffle(order)  # the order may only matter between readings with the same `time` and `received`
    place = {}
    for i in order:
        place.setdefault((readings[i]["time"], readings[i]["received"]), len(place))
    readings.sort(key=lambda reading: place[reading["time"], reading["received"]])
    high, extra = 40 + abs(data["alarm_on"]), []
    for reading in rng.sample(readings, min(4, len(readings))):  # sent before the others, or equal to one but listed later
        best = max(r["received"] for r in readings if r["time"] == reading["time"])
        received = rng.choice([reading["time"], best])
        extra.append({"time": reading["time"], "received": received, "value": rng.choice([-high, high]),
                      "suspect": rng.random() < 0.4})
    used = {reading["time"] for reading in readings}
    for time in start, end + 1:  # the second at which the first interval begins, and the one after the last ends
        if time not in used:
            extra.append({"time": time, "received": time, "value": rng.choice([-high, high]), "suspect": False})
            used.add(time)
    for _ in range(3):
        time = rng.randint(start + 1, end)
        if time not in used:
            extra.append({"time": time, "received": time + 2, "value": rng.choice([-high, high]), "suspect": True})
            used.add(time)
    return data | {"readings": readings + extra, "start": start, "width": width, "alarm_on": data["alarm_on"] + more,
                   "alarm_off": data["alarm_off"] + more}


def _corrected(data, rng):
    """Every reading is sent again later with a value that is higher by the same amount."""
    more = rng.choice([3, 11, -5, 200])
    readings, latest = [dict(reading) for reading in data["readings"]], {}
    for reading in readings:
        latest[reading["time"]] = max(latest.get(reading["time"], 0), reading["received"])
    for reading in data["readings"]:
        again = {"received": latest[reading["time"]] + 1 + reading["received"] - reading["time"], "value": reading["value"] + more}
        readings.insert(rng.randint(0, len(readings)) if len(latest) == len(data["readings"]) else len(readings),
                        reading | again)
    return data | {"readings": readings, "alarm_on": data["alarm_on"] + more, "alarm_off": data["alarm_off"] + more,
                   "percentile": rng.choice([1, 100])}


def _tail(data, rng):
    """More intervals after the last one, with readings at the alarm limits, and then a gap longer than `max_fill`."""
    width, end, on, off = data["width"], data["start"] + data["count"] * data["width"], data["alarm_on"], data["alarm_off"]
    readings = []
    for i, value in enumerate([on, off, off - 1, on]):
        last = end + (i + 1) * width
        readings.append({"time": last, "received": last, "value": value, "suspect": False})
        if width > 1:  # a higher value in the interval's first second: the median is the lower one
            readings.append({"time": last - width + 1, "received": last, "value": value + rng.randint(1, 9), "suspect": False})
    readings += [reading for reading in data["readings"] if reading["time"] <= end]
    return data | {"readings": readings, "count": data["count"] + 4 + data["max_fill"] + 2}


def compare(name, data, output, changed, changed_output):
    old, new = output["intervals"], changed_output["intervals"]
    if name in ("same", "corrected"):
        # Kind 3, both: the same amount added to every value and both limits adds it to every value of the answer and leaves the
        # alarm alone.
        more = changed["alarm_on"] - data["alarm_on"]
        for i, (a, b) in enumerate(zip(old, new)):
            if (a["readings"], a["alarm"]) != (b["readings"], b["alarm"]) or b["value"] != _plus(a["value"], more):
                return f"{name}: interval {i} doesn't follow from the one before the change"
            # Kind 3: labels are times, so they move and stretch with `start` and `width`.
            if (b["label"] - changed["start"]) * data["width"] != (a["label"] - data["start"]) * changed["width"]:
                return f"{name}: label {i} didn't move with the interval"
        if name == "same":
            # Kind 3: readings outside the intervals (the second at which one begins is not in it), suspect ones at new times,
            # ones received before another of the same time, and later ones in the list with the same `received`: no effect.
            if changed_output["summary"] != _plus(output["summary"], more):
                return "same: the summary doesn't follow"
        else:
            # Kind 3: of the readings with the same `time` only those received last count, so the old values are gone. The
            # percentile is now 1 or 100: with at most 100 values, that is the lowest or the highest.
            measured = [row["value"] for row in new if row["readings"]]
            if measured and changed_output["summary"] != (max if changed["percentile"] == 100 else min)(measured):
                return "corrected: the summary at percentile 1 or 100 is not the lowest or highest value"
            if (output["summary"] is None) != (changed_output["summary"] is None):
                return "corrected: a summary came or went"
        return None
    if name == "tail":
        # Kind 3: later intervals have no effect on earlier ones.
        if new[:len(old)] != old:
            return "tail: intervals added at the end changed earlier ones"
        tail, on, off, fill = new[len(old):], data["alarm_on"], data["alarm_off"], data["max_fill"]
        # Kind 3: the added readings are in the added intervals, the last second included, and of two values the lower counts.
        if [(row["readings"], row["value"]) for row in tail[:4]] != [(min(data["width"], 2), v) for v in (on, off, off - 1, on)]:
            return "tail: wrong readings or values in the added intervals"
        # Kind 3: on at `alarm_on` exactly, still on at `alarm_off` exactly, off below it, and on again.
        if [row["alarm"] for row in tail[:4]] != [True, True, False, True]:
            return "tail: wrong alarm at the limits"
        # Kind 3: of the added gap, `max_fill` intervals are filled and the rest has no value; the alarm stays as it was.
        if [(row["value"], row["alarm"]) for row in tail[4:]] != [(on, True)] * fill + [(None, True)] * 2:
            return "tail: wrong values or alarm in the gap"
    return None


def _plus(value, more):
    return None if value is None else value + more
