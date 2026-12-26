"""Properties of a right answer to sensor_rollup. The number in each comment is the kind."""

LATEST, LARGEST = 2 * 10**9, 10**6
ROW_KEYS = {"label", "readings", "value", "alarm"}


def check(data, output):
    """Why this output can't be right, or None."""
    # Kind 1, shape. Output: exactly the keys shown, integers, one entry per interval.
    if type(output) is not dict or set(output) != {"intervals", "summary"}:
        return "not an object with the keys intervals and summary"
    rows, summary = output["intervals"], output["summary"]
    if type(rows) is not list or len(rows) != data["count"]:
        return "not one entry per interval"
    for row in rows:
        if type(row) is not dict or set(row) != ROW_KEYS:
            return "an interval without exactly the right keys"
        if type(row["label"]) is not int or type(row["readings"]) is not int or type(row["alarm"]) is not bool:
            return "a label, readings or alarm of the wrong type"
        if row["value"] is not None and type(row["value"]) is not int:
            return "a value that is neither an integer nor null"
    if summary is not None and type(summary) is not int:
        return "a summary that is neither an integer nor null"

    # Kind 1, order. Intervals: they follow each other without gaps, each `width` long.
    if any(b["label"] - a["label"] != data["width"] for a, b in zip(rows, rows[1:])):
        return "labels are not one width apart"
    # Kind 1, bound. Intervals: a label is the time at which an interval ends, so it is after `start`.
    if rows[0]["label"] <= data["start"]:
        return "a label is not after start"

    good = [r for r in data["readings"] if not r["suspect"] and r["time"] > data["start"]]
    filled, gap = 0, False
    for row in rows:
        end, value = row["label"], row["value"]
        inside = [r for r in good if end - data["width"] < r["time"] <= end]
        # Kind 1, bound. Resent readings: one reading per time at most, and no suspect ones.
        if not 0 <= row["readings"] <= len({r["time"] for r in inside}):
            return f"interval {end}: more readings than there are times with a reading"
        if row["readings"]:
            # Kind 1, occurs in the input. Interval values: the median is one of the interval's own values.
            if value not in {r["value"] for r in inside}:
                return f"interval {end}: the value is not that of a reading in it"
            filled, gap = 0, False
        elif value is not None:
            # Kind 1, occurs in the input. Interval values: a filled value comes from an earlier interval.
            if not any(r["value"] == value and r["time"] <= end - data["width"] for r in good):
                return f"interval {end}: the filled value is not that of an earlier reading"
            # Kind 1, order. Interval values: no value again after a gap until the next interval with readings.
            if gap:
                return f"interval {end}: filled after an interval without a value"
            # Kind 1, bound. Interval values: at most `max_fill` intervals in a row are filled.
            filled += 1
            if filled > data["max_fill"]:
                return f"interval {end}: more than max_fill intervals filled in a row"
        else:
            gap = True

    # Kind 1, bound. Alarm: it is on only if some value so far was at or above `alarm_on`.
    reached = False
    for row in rows:
        reached = reached or (row["value"] is not None and row["value"] >= data["alarm_on"])
        if row["alarm"] and not reached:
            return f"interval {row['label']}: the alarm is on but no value has reached alarm_on"

    measured = [row["value"] for row in rows if row["readings"]]
    # Kind 1, shape. Output: the summary is null if no interval has readings, and only then.
    if (summary is None) != (not measured):
        return "the summary is null and there are intervals with readings, or the other way round"
    if measured:
        # Kind 1, occurs in the output. Summary: it is one of the values of intervals with readings.
        if summary not in measured:
            return "the summary is not the value of an interval with readings"
        # Kind 1, bound (upper only). Summary: its position is percentile * n / 100 rounded up.
        if 100 * sum(value < summary for value in measured) >= data["percentile"] * len(measured):
            return "too many values lie below the summary"
    return None


def changes(data, rng):
    """[(name, changed input)]"""
    made = [("redrawn", _redrawn(data, rng)), ("added", _added(data, rng))]
    others = [("limits", _limits(data, rng)), ("max_fill", _max_fill(data, rng)), ("twice", _twice(data))]
    others = [change for change in others if change[1]]
    made += rng.sample(others, min(2, len(others)))
    return [change for change in made if change[1]]


def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    before, after = output["intervals"], changed_output["intervals"]
    return COMPARE[name](data, output, before, changed, changed_output, after)


# redrawn: the same readings on another scale, with readings added that must have no effect.

def _redrawn(data, rng):
    width, count = data["width"], data["count"]
    scale = rng.randint(2, min(5, 86400 // width)) if width <= 43200 else 1
    new_width = width * scale
    span = new_width * count
    start = rng.choice([rng.randint(1, 100_000), rng.randint(1, 100_000), rng.randint(1, LATEST - span - 500_000)])
    new_value = _value_map(data, rng.randint(-1000, 1000))
    by_time = {}
    for reading in data["readings"]:
        if data["start"] < reading["time"] <= data["start"] + width * count:
            by_time.setdefault(reading["time"], []).append(reading)
    moved, last = {}, {}
    for time, group in by_time.items():
        new_time = start + (time - data["start"]) * scale - rng.choice([0, scale - 1, rng.randrange(scale)])
        order = sorted({r["received"] for r in group})
        lag = 1 + rng.choice([0, rng.randint(0, 2 * new_width)])
        last[new_time] = new_time + lag + len(order) - 1
        for r in group:
            moved[id(r)] = _reading(new_time, new_time + lag + order.index(r["received"]), new_value[r["value"]],
                                    r["suspect"])
    readings = [moved[id(r)] for r in data["readings"] if id(r) in moved]

    def any_value():
        return rng.choice([-LARGEST, LARGEST, 0, rng.randint(-2000, 2000)])

    extra = []
    for time in (start, start - rng.randint(1, start), start + span + 1, start + span + rng.randint(1, 2 * new_width)):
        if rng.random() < 0.6:
            extra.append([_reading(time, time + rng.randint(0, 9), any_value(), False)])
    for _ in range(2):
        time = start + rng.randint(1, span)
        if time not in last:
            last[time] = time + 5
            group = [_reading(time, time + 5, any_value(), True)]
            if rng.random() < 0.7:
                group.append(_reading(time, time + rng.choice([0, 4, 5]), any_value(), False))
            extra.append(group)
    for time in rng.sample(sorted(last), min(3, len(last))):
        received = rng.choice([time, last[time] - 1, last[time]])
        extra.append([_reading(time, received, any_value(), rng.random() < 0.3)])
    for group in extra:
        if len(readings) + len(group) <= 200:
            readings += group
    return {**data, "readings": _mixed(rng, readings), "start": start, "width": new_width,
            "alarm_on": new_value[data["alarm_on"]], "alarm_off": new_value[data["alarm_off"]]}


def _compare_redrawn(data, output, before, changed, changed_output, after):
    scale = changed["width"] // data["width"]
    new_value = _value_map(data, 0)
    move = changed["alarm_off"] - new_value[data["alarm_off"]]
    new_value = {None: None, **{value: new + move for value, new in new_value.items()}}
    for a, b in zip(before, after):
        # Kind 3, shift and scale of the times. Intervals: labels move and stretch with `start` and `width`.
        if b["label"] - changed["start"] != (a["label"] - data["start"]) * scale:
            return "labels don't move with the times"
        # Kind 3, scale and items without effect. Intervals: an interval has its end and not its beginning, and readings
        # outside are ignored. Resent readings: only the highest `received` counts, then the first in the list; a
        # suspect one is removed after that. The order of the list means nothing else.
        if a["readings"] != b["readings"]:
            return f"interval {b['label']}: readings changed by something without effect"
        # Kind 3, as above. Interval values: a median or filled value is picked by order, so it moves with the values.
        if new_value.get(a["value"], "none") != b["value"]:
            return f"interval {b['label']}: the value doesn't move with the values of the readings"
        # Kind 3, as above. Alarm: it depends only on how the values compare with the limits, which moved along.
        if a["alarm"] != b["alarm"]:
            return f"interval {b['label']}: the alarm changed though values and limits moved together"
    # Kind 3, as above. Summary: a percentile is picked by order, so it moves with the values.
    if new_value.get(output["summary"], "none") != changed_output["summary"]:
        return "the summary doesn't move with the values of the readings"
    return None


def _value_map(data, lowest):
    """New numbers in the same order, unevenly spaced, for the values and alarm limits of the input."""
    values = sorted({r["value"] for r in data["readings"]} | {data["alarm_on"], data["alarm_off"]})
    return {value: lowest + n * (n + 3) for n, value in enumerate(values)}


# added: at most one more reading per interval, at a time that had none.

def _added(data, rng):
    start, width, used = data["start"], data["width"], {r["time"] for r in data["readings"]}
    values = [r["value"] for r in data["readings"]]
    on, off = data["alarm_on"], data["alarm_off"]
    busy = {(time - start - 1) // width for time in used}
    room = min(200 - len(data["readings"]), 12)
    new = []
    for i in rng.sample(range(data["count"]), data["count"]):
        first, end = start + i * width + 1, start + (i + 1) * width
        time = rng.choice([end, end, first, rng.randint(first, end)])
        if len(new) >= room or time in used or end > LATEST or rng.random() < (0.3 if i in busy else 0.5):
            continue
        if i in busy:
            value = rng.choice([min(LARGEST, max(values) + rng.randint(1, 50)), max(-LARGEST, min(values) - rng.randint(1, 50))])
        else:
            value = rng.choice([on, on, max(-LARGEST, on - 1), off, off, max(-LARGEST, off - 1), max(-LARGEST, off - 1)])
        new.append(_reading(time, min(LATEST, time + rng.randint(0, 9)), value, False))
    return {**data, "readings": data["readings"] + new} if new else None


def _compare_added(data, output, before, changed, changed_output, after):
    new = changed["readings"][len(data["readings"]):]
    values = [r["value"] for r in data["readings"]]
    touched, was, now, last = False, False, False, None
    same_values = True
    for a, b in zip(before, after):
        inside = [r["value"] for r in new if b["label"] - changed["width"] < r["time"] <= b["label"]]
        place = f"interval {b['label']}"
        # Kind 3, item added. Intervals: a reading counts in the interval that has its time, end included, and in no other.
        if b["label"] != a["label"] or b["readings"] != a["readings"] + len(inside):
            return f"{place}: readings didn't grow by those added in it"
        touched = touched or bool(inside)
        # Kind 3, item added. Interval values and Alarm: both go forward only, so nothing changes before the first addition.
        if not touched and a != b:
            return f"{place}: changed by a later reading"
        if inside and not a["readings"]:
            # Kind 3, item added. Interval values: the median of the only reading is its value.
            if b["value"] != inside[0]:
                return f"{place}: its only reading was added, but the value is another"
            # Kind 3, item added. Alarm: on at or above `alarm_on`, off below `alarm_off`, otherwise as it was.
            state = True if inside[0] >= data["alarm_on"] else False if inside[0] < data["alarm_off"] else now
            if b["alarm"] != state:
                return f"{place}: the alarm doesn't follow the value added"
        elif inside:
            top, bottom = inside[0] >= max(values), inside[0] <= min(values)
            # Kind 3, item added. Interval values: the lower middle value stays when a highest one joins an odd number
            # or a lowest one joins an even number; otherwise it can only move towards the addition.
            if (top and a["readings"] % 2 or bottom and a["readings"] % 2 == 0) and a["value"] != b["value"]:
                return f"{place}: the lower middle value should have stayed"
            if top and b["value"] < a["value"] or bottom and b["value"] > a["value"]:
                return f"{place}: the value moved away from the reading added"
        elif a["readings"]:
            # Kind 3, item added. Interval values: a median depends on the interval's own readings only.
            if a["value"] != b["value"]:
                return f"{place}: the value changed with a reading elsewhere"
        elif a["value"] is not None:
            # Kind 3, item added. Interval values: a filled interval stays filled, with the new value just before it.
            if b["value"] != last:
                return f"{place}: the filled value didn't follow the interval before it"
        # Kind 3, item added. Alarm: with the same state before and the same value, the state after is the same.
        if was == now and a["value"] == b["value"] and a["alarm"] != b["alarm"]:
            return f"{place}: the alarm changed without a reason"
        if b["readings"] and a["value"] != b["value"] or not a["readings"] and b["readings"]:
            same_values = False
        was, now, last = a["alarm"], b["alarm"], b["value"]
    # Kind 3, item added. Summary: it depends on the values of intervals with readings only.
    if same_values and output["summary"] != changed_output["summary"]:
        return "the summary changed though no interval value did"
    return None


# limits: other alarm limits and another percentile.

def _limits(data, rng):
    values = [r["value"] for r in data["readings"] if not r["suspect"]]
    lower = [value for value in values if value <= data["alarm_on"] and value != data["alarm_off"]]
    if not lower:
        return None
    limit = rng.choice([min(lower), rng.choice(lower), rng.choice(lower)])
    limits = {"alarm_off": limit}
    if rng.random() < 0.4:
        limits["alarm_on"] = limit
    return {**data, **limits, "percentile": rng.choice([1, 100, rng.randint(1, 100)])}


def _compare_limits(data, output, before, changed, changed_output, after):
    on, off = changed["alarm_on"], changed["alarm_off"]
    # Kind 3, limits changed. Alarm: `alarm_off` has no say in when the alarm first turns on.
    if on == data["alarm_on"] and _first_on(before) != _first_on(after):
        return "the alarm first turns on elsewhere with another alarm_off"
    held = False
    for a, b in zip(before, after):
        place = f"interval {b['label']}"
        # Kind 3, limits changed. Interval values: labels, readings and values don't depend on the alarm limits.
        if any(a[key] != b[key] for key in ("label", "readings", "value")):
            return f"{place}: changed with the alarm limits or the percentile"
        # Kind 3, limits changed. Alarm: with lower limits it is never off where it was on, with higher ones never on
        # where it was off.
        if off <= data["alarm_off"] and a["alarm"] and not b["alarm"]:
            return f"{place}: lower limits turned the alarm off"
        if off >= data["alarm_off"] and on == data["alarm_on"] and b["alarm"] and not a["alarm"]:
            return f"{place}: a higher alarm_off turned the alarm on"
        # Kind 3, `alarm_off` changed. Alarm: once on, it stays on while no value is below the new `alarm_off`.
        if held and not b["alarm"] and (b["value"] is None or b["value"] >= off):
            return f"{place}: the alarm went off without a value below the new alarm_off"
        # Kind 3, `alarm_on` changed. Alarm: a value at or above the new `alarm_on` turns it on.
        if on != data["alarm_on"] and b["value"] is not None and b["value"] >= on and not b["alarm"]:
            return f"{place}: the alarm is off at a value that reaches the new alarm_on"
        held = b["alarm"]
    old, new = output["summary"], changed_output["summary"]
    if old is None or new is None:
        return None
    # Kind 3, percentile changed. Summary: a higher percentile never has a lower position.
    if (changed["percentile"] - data["percentile"]) * (new - old) < 0 or (
            changed["percentile"] == data["percentile"] and new != old):
        return "the summary moved against the percentile"
    # Kind 3, percentile raised to 100. Summary: position n, so no value is above it.
    if changed["percentile"] == 100 and any(row["readings"] and row["value"] > new for row in before):
        return "a value lies above the 100th percentile"
    # Kind 3, percentile lowered to 1. Summary: n is at most 100, so position 1 and no value is below it.
    if changed["percentile"] == 1 and any(row["readings"] and row["value"] < new for row in before):
        return "a value lies below the 1st percentile"
    return None


def _first_on(rows):
    return next((i for i, row in enumerate(rows) if row["alarm"]), None)


# max_fill: another limit on filling.

def _max_fill(data, rng):
    old = data["max_fill"]
    new = rng.choice([n for n in (old + 1, old + 1, old + 2, old - 1, 0, 100) if 0 <= n <= 100 and n != old])
    return {**data, "max_fill": new}


def _compare_max_fill(data, output, before, changed, changed_output, after):
    # Kind 3, max_fill changed. Summary: filled intervals and those without a value are left out.
    if output["summary"] != changed_output["summary"]:
        return "the summary changed with max_fill"
    for a, b in zip(before, after):
        # Kind 3, max_fill changed. Alarm: a filled value repeats the one before and an interval without a value leaves the
        # alarm as it was, so filling has no effect on it. Readings and labels don't depend on it.
        if any(a[key] != b[key] for key in ("label", "readings", "alarm")):
            return f"interval {b['label']}: label, readings or alarm changed with max_fill"
    more = changed["max_fill"] - data["max_fill"]
    low, high = (before, after) if more > 0 else (after, before)
    for a, b in zip(low, high):
        # Kind 3, max_fill changed. Interval values: what is filled with the lower limit is filled alike with the higher.
        if (a["value"] is not None or a["readings"]) and a["value"] != b["value"]:
            return f"interval {b['label']}: the value changed with max_fill"
    seen, run = False, []
    for a, b in [*zip(low, high), (None, None)]:
        if a and not a["readings"]:
            run.append((a["value"], b["value"]))
            continue
        # Kind 3, max_fill changed. Interval values: every gap gets as many more filled intervals as the limit grew,
        # or fewer if the gap ends before.
        if seen and run:
            grown = sum(y is not None for _, y in run) - sum(x is not None for x, _ in run)
            if grown > abs(more) or grown < abs(more) and run[-1][1] is None:
                return "a gap wasn't filled further by the change of max_fill"
        seen, run = True, []
    return None


# twice: the whole series once more, right after itself.

def _twice(data):
    start, span = data["start"], data["width"] * data["count"]
    inside = [r for r in data["readings"] if start < r["time"] <= start + span]
    if 2 * data["count"] > 100 or 2 * len(inside) > 200:
        return None
    if any(r["received"] + span > LATEST for r in inside):
        return None
    again = [{**r, "time": r["time"] + span, "received": r["received"] + span} for r in inside]
    return {**data, "readings": inside + again, "count": 2 * data["count"]}


def _compare_twice(data, output, before, changed, changed_output, after):
    # Kind 3, items added after the end. Intervals: the first ones have the same readings, and nothing later matters.
    if after[:len(before)] != before:
        return "the intervals changed with later ones added"
    seen = False
    for a, b in zip(before, after[len(before):]):
        seen = seen or a["readings"] > 0
        # Kind 3, shift. Intervals and Interval values: the copy has the same readings, medians and gaps, except that
        # the gap before its first readings is no longer at the beginning.
        if a["readings"] != b["readings"] or seen and a["value"] != b["value"]:
            return f"interval {b['label']}: differs from the interval it copies"
    # Kind 3, every value twice. Summary: n doubles and so does percentile * n / 100, which leaves the same value.
    if output["summary"] != changed_output["summary"]:
        return "the summary changed though every value came twice"
    return None


COMPARE = {"redrawn": _compare_redrawn, "added": _compare_added, "limits": _compare_limits,
           "max_fill": _compare_max_fill, "twice": _compare_twice}


def _reading(time, received, value, suspect):
    return {"time": time, "received": received, "value": value, "suspect": suspect}


def _mixed(rng, readings):
    """A new order in which readings with the same time and received keep theirs."""
    places = {}
    for reading in readings:
        places.setdefault((reading["time"], reading["received"]), []).append(reading)
    turn = {key: iter(group) for key, group in places.items()}
    return [next(turn[r["time"], r["received"]]) for r in rng.sample(readings, len(readings))]
