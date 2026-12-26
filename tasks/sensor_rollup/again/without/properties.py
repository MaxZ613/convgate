"""Properties of a right answer for sensor_rollup. Kinds: 1 a fact, 2 a conserved total, 3 the effect of a known change."""
LATEST, LARGEST = 2 * 10**9, 10**6
MOST_READINGS, MOST_INTERVALS = 200, 100
ROW_KEYS = {"label", "readings", "value", "alarm"}


# ---------------------------------------------------------------- one answer

def check(data, output):
    # Kind 1. Output: the keys, the types, `count` intervals.
    if type(output) is not dict or set(output) != {"intervals", "summary"}:
        return "not an object with the keys intervals and summary"
    rows, summary = output["intervals"], output["summary"]
    if type(rows) is not list or len(rows) != data["count"]:
        return "not a list of count intervals"
    for i, row in enumerate(rows):
        if type(row) is not dict or set(row) != ROW_KEYS:
            return f"interval {i}: wrong keys"
        if type(row["label"]) is not int or type(row["readings"]) is not int or type(row["alarm"]) is not bool:
            return f"interval {i}: wrong type"
        if row["value"] is not None and type(row["value"]) is not int:
            return f"interval {i}: value is not an integer or null"
        if row["readings"] < 0:
            return f"interval {i}: a negative number of readings"
    if summary is not None and type(summary) is not int:
        return "summary is not an integer or null"

    # Kind 1. Intervals: they follow each other without gaps, and each ends after `start`.
    for i, row in enumerate(rows):
        if row["label"] <= data["start"]:
            return f"interval {i} ends no later than start"
        if i and row["label"] - rows[i - 1]["label"] != data["width"]:
            return f"interval {i} does not end one width after the one before"

    # Kind 1. Resent readings: at most one reading is used for each time.
    if sum(row["readings"] for row in rows) > len({reading["time"] for reading in data["readings"]}):
        return "more readings used than there are times"

    # Kind 1. Interval values: a median is one of the values, and suspect readings are not used.
    values = {reading["value"] for reading in data["readings"] if not reading["suspect"]}
    filled = 0
    for i, row in enumerate(rows):
        if row["value"] is not None and row["value"] not in values:
            return f"interval {i}: no usable reading has this value"
        # Kind 1. Interval values: an interval with readings has a value.
        if row["readings"] and row["value"] is None:
            return f"interval {i}: readings but no value"
        # Kind 1. Interval values: at most `max_fill` intervals in a row are filled, and only after one with a value.
        filled = filled + 1 if not row["readings"] and row["value"] is not None else 0
        if filled > data["max_fill"]:
            return f"interval {i}: more than max_fill filled in a row"
        if filled and (i == 0 or rows[i - 1]["value"] is None):
            return f"interval {i}: filled, but there is no value just before it"

    # Kind 1. Alarm: it is off at first and only turns on at a value at or above `alarm_on`.
    reached = False
    for i, row in enumerate(rows):
        reached = reached or row["value"] is not None and row["value"] >= data["alarm_on"]
        if row["alarm"] and not reached:
            return f"interval {i}: alarm on, but no value has reached alarm_on"

    # Kind 1. Summary: it is one of the values of the intervals with readings, and there is one if there are such intervals.
    own = _own(output)
    if summary is None:
        return "no summary, but there are intervals with readings" if own else None
    if summary not in own:
        return "summary is not the value of an interval with readings"
    # Kind 1. Summary: an upper bound; fewer than `percentile` in 100 of the values lie below it.
    if 100 * sum(value < summary for value in own) >= data["percentile"] * len(own):
        return "too many values lie below the summary"
    return None


def _own(output):
    return [row["value"] for row in output["intervals"] if row["readings"]]


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    summary = [("repeated", _repeated(data)), ("repeated higher", _repeated_higher(data))]
    others = [("moved", _moved(data, rng)), ("fill limit", _fill_limit(data, rng)), ("earlier start", _earlier(data, rng))]
    rng.shuffle(summary)
    rng.shuffle(others)
    main = [("no effect", _no_effect(data, rng)), ("more intervals", _more_intervals(data, rng)),
            ("at the ends", _at_the_ends(data, rng))]
    made = [*main, summary[0], *others[:1], *summary[1:]]
    return [(name, changed) for name, changed in made if changed]


def _with(data, readings, **fields):
    return {**data, **fields, "readings": [dict(reading) for reading in readings]}


def _reading(time, received, value, suspect=False):
    return {"time": time, "received": min(received, LATEST), "value": value, "suspect": suspect}


def _end(data):
    return data["start"] + data["width"] * data["count"]


def _outer_values(data):
    """A value below and one above all others, as far as the limits allow."""
    values = [reading["value"] for reading in data["readings"]] or [0]
    return max(min(values) - 1, -LARGEST), min(max(values) + 1, LARGEST)


def _no_effect(data, rng):
    """Adds readings that the spec leaves out."""
    readings, start, end = data["readings"], data["start"], _end(data)
    outer = _outer_values(data)
    taken = {reading["time"] for reading in readings}
    front, back = [], []

    def free_time():
        for _ in range(20):
            time = rng.randint(start + 1, min(end, LATEST))
            if time not in taken:
                taken.add(time)
                return time
        return None

    # In none of the intervals.
    groups = [[_reading(time, time + rng.randint(0, 9), rng.choice(outer))]
              for time in (start, start - 1, end + 1) if 0 <= time <= LATEST]
    if start < LATEST:
        # Suspect; suspect and received last; suspect and first of those that share the highest `received`.
        for older in (None, 1, 0):
            time = free_time()
            if time is None or time + 3 > LATEST:
                continue
            group = [_reading(time, time + 3, rng.choice(outer), True)]
            if older is not None:
                group.append(_reading(time, time + 3 - older, rng.choice(outer)))
            groups.append(group)
    # Resent, but received before the one that is used, or together with it and later in `readings`.
    times = sorted({reading["time"] for reading in readings if start < reading["time"] <= end})
    for time in rng.sample(times, min(3, len(times))):
        highest = max(reading["received"] for reading in readings if reading["time"] == time)
        groups.append([_reading(time, highest, rng.choice(outer), rng.random() < 0.3)])
        if highest > time:
            groups.append([_reading(time, highest - 1, rng.choice(outer), rng.random() < 0.3)])
            if rng.random() < 0.5:
                front.append(groups.pop()[0])
    room = MOST_READINGS - len(readings)
    front = front[:room]
    rng.shuffle(groups)
    for group in groups:
        if len(front) + len(back) + len(group) <= room:
            back += group
    return _with(data, [*front, *readings, *back]) if front or back else None


def _tail(data, gap):
    """The values of the added intervals; None for one without readings."""
    on, off = data["alarm_on"], data["alarm_off"]
    return [off - 1, on, *[None] * gap, off, off - 1, on - 1]


def _more_intervals(data, rng):
    """Adds intervals at the end, each with one reading or none."""
    end, width = _end(data), data["width"]
    kept = [reading for reading in data["readings"] if reading["time"] <= end]
    room = min(MOST_INTERVALS - data["count"], (LATEST - end) // width) - 5
    if room < 0 or data["alarm_off"] - 1 < -LARGEST or len(kept) + 5 > MOST_READINGS:
        return None
    tail = _tail(data, min(data["max_fill"] + 1, room, 6))
    added = []
    for i, value in enumerate(tail):
        if value is not None:
            first, last = end + i * width + 1, end + (i + 1) * width
            time = rng.choice((first, last, last, rng.randint(first, last)))
            added.append(_reading(time, time + rng.randint(0, 2 * width), value))
    rng.shuffle(added)
    return _with(data, kept + added, count=data["count"] + len(tail))


def _at_the_ends(data, rng):
    """Adds readings, higher or lower than all others, at the second at which an interval ends."""
    taken = {reading["time"] for reading in data["readings"]}
    values = [reading["value"] for reading in data["readings"]] or [0]
    choices = [value for value in (min(values) - 1, max(values) + 1) if -LARGEST <= value <= LARGEST]
    ends = [data["start"] + (i + 1) * data["width"] for i in range(data["count"])]
    ends = [time for time in ends if time <= LATEST and time not in taken]
    room = min(len(ends), MOST_READINGS - len(taken), MOST_READINGS - len(data["readings"]))
    if not choices or room <= 0:
        return None
    chosen = rng.sample(ends, rng.randint((room + 1) // 2, room))
    return _with(data, data["readings"] + [_reading(time, time, rng.choice(choices)) for time in chosen])


def _copy(data, higher, percentile):
    """The whole series once more, right after itself, with values that are `higher` by so much."""
    length = data["width"] * data["count"]
    kept = [reading for reading in data["readings"] if data["start"] < reading["time"] <= _end(data)]
    if 2 * data["count"] > MOST_INTERVALS or 2 * len(kept) > MOST_READINGS:
        return None
    if any(r["received"] + length > LATEST or r["value"] + higher > LARGEST for r in kept):
        return None
    again = [_reading(r["time"] + length, r["received"] + length, r["value"] + higher, r["suspect"]) for r in kept]
    return _with(data, kept + again, count=2 * data["count"], percentile=percentile)


def _repeated(data):
    return _copy(data, 0, data["percentile"])


def _step(data):
    low, high = _outer_values(data)
    return high - low + 1


def _repeated_higher(data):
    return _copy(data, _step(data), 50)


def _moved(data, rng):
    """Other times, values and order: nothing else about the series changes."""
    readings = data["readings"]
    low = -min([data["start"], *(reading["time"] for reading in readings)])
    high = LATEST - max([data["start"], *(reading["received"] for reading in readings)])
    shift = rng.randint(max(low, -5000), min(high, 5000))
    later = rng.randint(0, min(high - shift, 5000))
    times, limits = rng.choice((1, 2, 3)), (data["alarm_on"], data["alarm_off"])
    values = [reading["value"] for reading in readings] + [*limits]
    plus = -times * rng.choice(values)
    if any(abs(times * value + plus) > LARGEST for value in values):
        times, plus = 1, 0
    moved = [_reading(r["time"] + shift, r["received"] + shift + later, times * r["value"] + plus, r["suspect"])
             for r in readings]
    # Readings with the same `time` and `received` keep their order.
    places = list(range(len(moved)))
    rng.shuffle(places)
    same = {}
    for reading in moved:
        same.setdefault((reading["time"], reading["received"]), []).append(reading)
    turns = {key: iter(group) for key, group in same.items()}
    moved = [next(turns[moved[place]["time"], moved[place]["received"]]) for place in places]
    return _with(data, moved, start=data["start"] + shift,
                 alarm_on=times * limits[0] + plus, alarm_off=times * limits[1] + plus)


def _fill_limit(data, rng):
    limit = data["max_fill"]
    if limit == 0 or limit < 100 and rng.random() < 0.5:
        return _with(data, data["readings"], max_fill=limit + 1)
    return _with(data, data["readings"], max_fill=0)


def _earlier(data, rng):
    room = min(MOST_INTERVALS - data["count"], data["start"] // data["width"], 3)
    if room < 1:
        return None
    more = rng.randint(1, room)
    kept = [reading for reading in data["readings"] if reading["time"] > data["start"]]
    return _with(data, kept, start=data["start"] - more * data["width"], count=data["count"] + more)


# ---------------------------------------------------------------- two answers

def compare(name, data, output, changed, changed_output):
    return COMPARE[name](data, output, changed, changed_output)


def _same_rows(before, after, keys=("label", "readings", "value", "alarm")):
    for i, (old, new) in enumerate(zip(before, after)):
        for key in keys:
            if old[key] != new[key]:
                return f"interval {i}: {key} went from {old[key]} to {new[key]}"
    return None


def _same_summary(output, changed_output):
    return None if output["summary"] == changed_output["summary"] else "the summary changed"


def _compare_no_effect(data, output, changed, changed_output):
    # Kind 3. Intervals and Resent readings: a reading in none of the intervals, a suspect one, one that a suspect one
    # replaces, and one that loses against another of the same time are not used, so adding them changes nothing.
    problem = _same_rows(output["intervals"], changed_output["intervals"]) or _same_summary(output, changed_output)
    return problem and f"readings without effect were added: {problem}"


def _compare_more_intervals(data, output, changed, changed_output):
    # Kind 3. Intervals: what is added after the last interval doesn't change the ones before it.
    old, new = output["intervals"], changed_output["intervals"]
    if problem := _same_rows(old, new):
        return f"intervals were added at the end: {problem}"
    gap = len(new) - len(old) - 5
    added = new[len(old):]
    for i, (value, row) in enumerate(zip(_tail(data, gap), added)):
        # Kind 3. Interval values: an added interval with one added reading has that reading's value.
        if value is not None and (row["readings"], row["value"]) != (1, value):
            return f"added interval {i} does not have its one added reading"
        # Kind 3. Interval values: of the added intervals without readings, `max_fill` are filled and any further ones not.
        if value is None and (row["readings"], row["value"]) != (0, data["alarm_on"] if i - 2 < data["max_fill"] else None):
            return f"added interval {i} without readings is not filled as max_fill says"
        # Kind 3. Alarm: off by a value below `alarm_off`, on by one at `alarm_on`, still on without readings or a value and
        # at `alarm_off`, off by one below `alarm_off`, still off at one below `alarm_on`.
        if row["alarm"] != (1 <= i <= 2 + gap):
            return f"added interval {i}: the added value does not lead to this alarm"
    return None


def _compare_at_the_ends(data, output, changed, changed_output):
    added = {reading["time"]: reading["value"] for reading in changed["readings"][len(data["readings"]):]}
    highest = max((reading["value"] for reading in data["readings"]), default=0)
    for i, (old, new) in enumerate(zip(output["intervals"], changed_output["intervals"])):
        value = added.get(old["label"])
        # Kind 3. Intervals: an interval includes the second at which it ends, which is its label. So it gets the reading
        # added at that second, and no other interval does.
        if new["label"] != old["label"] or new["readings"] != old["readings"] + (value is not None):
            return f"interval {i}: wrong number of readings after some were added at the ends of intervals"
        if value is None:
            # Kind 3. Interval values: the value of an interval with readings only depends on its own.
            if old["readings"] and new["value"] != old["value"]:
                return f"interval {i}: value changed, but no reading was added to it"
        elif not old["readings"]:
            # Kind 3. Interval values: the added reading is the only one.
            if new["value"] != value:
                return f"interval {i}: value is not that of its only reading, which was added"
        # Kind 3. Interval values: with an even number the median is the lower middle value. So it stays when a highest
        # value joins an odd number or a lowest one an even number; otherwise it can only move towards the added value.
        elif (value > highest) == (old["readings"] % 2 == 1):
            if new["value"] != old["value"]:
                return f"interval {i}: the added reading should not move the median"
        elif (new["value"] < old["value"]) if value > highest else (new["value"] > old["value"]):
            return f"interval {i}: the median moved away from the added reading"
    return None


def _compare_copy(data, output, changed_output, higher):
    # Kind 3. Intervals, Interval values: the added copy doesn't change the intervals before it, and its intervals with
    # readings have the same number of readings and the same values, higher by what was added to the readings.
    old, new = output["intervals"], changed_output["intervals"]
    if problem := _same_rows(old, new):
        return f"the series was repeated: {problem}"
    for i, (first, again) in enumerate(zip(old, new[len(old):])):
        if first["readings"] != again["readings"]:
            return f"the copy of interval {i} has another number of readings"
        if first["readings"] and first["value"] + higher != again["value"]:
            return f"the copy of interval {i} does not have the value that belongs to it"
    return None


def _compare_repeated(data, output, changed, changed_output):
    # Kind 3. Summary: with every value there twice, the same percentile is the same value.
    return _compare_copy(data, output, changed_output, 0) or _same_summary(output, changed_output)


def _compare_repeated_higher(data, output, changed, changed_output):
    if problem := _compare_copy(data, output, changed_output, _step(data)):
        return problem
    # Kind 3. Summary: n higher values were added to the n there were, so percentile 50 is at position n: the highest of
    # the old ones.
    if changed_output["summary"] != max(_own(output), default=None):
        return "as many higher values were added, but percentile 50 is not the highest of the old ones"
    return None


def _value_map(data, changed):
    """The scale and the shift that turned the values and alarm limits of `data` into those of `changed`."""
    old, new = (sorted([x["alarm_on"], x["alarm_off"], *(reading["value"] for reading in x["readings"])])
                for x in (data, changed))
    times = (new[-1] - new[0]) // (old[-1] - old[0]) if old[-1] > old[0] else 1
    return times, new[0] - times * old[0]


def _compare_moved(data, output, changed, changed_output):
    # Kind 3. Input: `readings` is in no particular order, and `received` only counts in comparison. A shift of all times
    # shifts the labels. A shift or scale of all values and alarm limits does the same to values and summary.
    shift = changed["start"] - data["start"]
    times, plus = _value_map(data, changed)

    def moved(value):
        return None if value is None else times * value + plus

    expected = [{**row, "label": row["label"] + shift, "value": moved(row["value"])} for row in output["intervals"]]
    if problem := _same_rows(expected, changed_output["intervals"]):
        return f"times, values and order were changed: {problem}"
    if moved(output["summary"]) != changed_output["summary"]:
        return "the summary did not move along with the values"
    return None


def _compare_fill_limit(data, output, changed, changed_output):
    # Kind 3. Summary, Alarm: filled intervals are left out of the summary, and neither a repeated value nor a missing one
    # switches the alarm. So another limit changes no more than the values of intervals without readings.
    old, new = output["intervals"], changed_output["intervals"]
    problem = _same_rows(old, new, ("label", "readings", "alarm")) or _same_summary(output, changed_output)
    if problem:
        return f"max_fill was changed: {problem}"
    for i, (before, after) in enumerate(zip(old, new)):
        if before["readings"]:
            if before["value"] != after["value"]:
                return f"max_fill was changed: the value of interval {i}, which has readings, changed"
        # Kind 3. Interval values: with `max_fill` 0 no interval is filled.
        elif changed["max_fill"] == 0:
            if after["value"] is not None:
                return f"interval {i} is filled although max_fill is now 0"
        # Kind 3. Interval values: with a limit that is one higher, what was filled stays, and the first interval that was
        # left without a value after one with a value is filled from it. The others stay without.
        else:
            just_before = old[i - 1]["value"] if i else None
            if after["value"] != (just_before if before["value"] is None else before["value"]):
                return f"interval {i}: max_fill is one higher, but that does not explain the value"
    return None


def _compare_earlier(data, output, changed, changed_output):
    # Kind 3. Intervals, Interval values: intervals without readings, added before the first, have no value and no alarm,
    # and change nothing after them.
    more = changed["count"] - data["count"]
    old, new = output["intervals"], changed_output["intervals"]
    for i, row in enumerate(new[:more]):
        if row["readings"] or row["value"] is not None or row["alarm"]:
            return f"interval {i}, added before the first and without readings, is not empty"
    problem = _same_rows(old, new[more:]) or _same_summary(output, changed_output)
    return problem and f"empty intervals were added before the first: {problem}"


COMPARE = {
    "no effect": _compare_no_effect,
    "more intervals": _compare_more_intervals,
    "at the ends": _compare_at_the_ends,
    "repeated": _compare_repeated,
    "repeated higher": _compare_repeated_higher,
    "moved": _compare_moved,
    "fill limit": _compare_fill_limit,
    "earlier start": _compare_earlier,
}
