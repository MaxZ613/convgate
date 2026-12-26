"""Properties of a right answer, from spec.md. The number in each comment is the kind: 1 a fact about the output, 2 a total,
3 what a known change of the input does."""
LATEST, LARGEST, MOST = 2 * 10**9, 10**6, 200
ROW = {"label", "readings", "value", "alarm"}


def _is_int(value):
    return type(value) is int


# ---------------------------------------------------------------- one output

def check(data, output):
    # Kind 1, shape. "Objects have exactly the keys shown. Numbers are integers", "one entry per interval, `count` in all".
    if type(output) is not dict or set(output) != {"intervals", "summary"}:
        return "not an object with the keys intervals and summary"
    rows, summary = output["intervals"], output["summary"]
    if type(rows) is not list or len(rows) != data["count"]:
        return "intervals is not a list of `count` entries"
    for i, row in enumerate(rows):
        if type(row) is not dict or set(row) != ROW:
            return f"interval {i}: wrong keys"
        if not _is_int(row["label"]) or not _is_int(row["readings"]) or type(row["alarm"]) is not bool:
            return f"interval {i}: a field has the wrong type"
        if row["value"] is not None and not _is_int(row["value"]):
            return f"interval {i}: value is neither an integer nor null"
    if summary is not None and not _is_int(summary):
        return "summary is neither an integer nor null"

    # Kind 1, order and bound. "earliest first"; the label is the time at which an interval ends, so it is after `start`.
    labels = [row["label"] for row in rows]
    if labels[0] <= data["start"]:
        return "the first label is not after start"
    if any(a >= b for a, b in zip(labels, labels[1:])):
        return "the labels don't increase"

    # Kind 1, bound. One reading is used per `time`, and an interval has `width` seconds.
    if any(not 0 <= row["readings"] <= data["width"] for row in rows):
        return "an interval has a negative number of readings, or more than it has seconds"

    # Kind 2, total. "Of all readings with the same `time`, only [one] is used", "Suspect readings are removed", "Readings that
    # fall in none of the `count` intervals are ignored": over all intervals, at most one reading per time is counted, and
    # none is lost at a time without a suspect reading. The second half is left out for a single interval.
    first, last = data["start"], data["start"] + data["width"] * data["count"]
    inside = [reading for reading in data["readings"] if first < reading["time"] <= last]
    times = {reading["time"] for reading in inside}
    doubtful = {reading["time"] for reading in inside if reading["suspect"]}
    total = sum(row["readings"] for row in rows)
    if total > len(times):
        return "more readings are counted than there are times"
    if data["count"] > 1 and total < len(times - doubtful):
        return "fewer readings are counted than there are times without a suspect reading"

    # Kind 1, occurs in the input. The median is one of the values ("the lower of the two middle values"), a filled interval
    # repeats one, and suspect or ignored readings give none.
    known = {reading["value"] for reading in inside if not reading["suspect"]}
    if any(row["value"] is not None and row["value"] not in known for row in rows):
        return "a value is not that of any reading that could be used"

    before, filled = None, 0
    for i, row in enumerate(rows):
        if row["readings"]:
            # Kind 1. An interval with remaining readings has a value.
            if row["value"] is None:
                return f"interval {i} has readings but no value"
            filled = 0
        elif row["value"] is not None:
            # Kind 1. A filled interval "takes the value of the interval just before it".
            if row["value"] != before:
                return f"interval {i} has no readings and a value that the interval before it doesn't have"
            # Kind 1, bound. "At most `max_fill` intervals in a row are filled."
            filled += 1
            if filled > data["max_fill"]:
                return f"interval {i}: more than max_fill intervals in a row are filled"
        before = row["value"]

    # Kind 1. "`summary` is `null` if no interval has readings"; otherwise it is the value of an interval that isn't filled.
    measured = {row["value"] for row in rows if row["readings"]}
    if (summary is None) != (not measured):
        return "summary is null although an interval has readings, or the other way round"
    if measured and summary not in measured:
        return "summary is not the value of an interval with readings"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    made = [_noise(data, rng), _extend(data, rng), _stretch(data, rng), _settings(data, rng)]
    if rng.random() < 0.5:
        made.append(_add(data, rng))
    return [change for change in made if change]


def compare(name, data, output, changed, changed_output):
    kind, *words = name.split()
    return COMPARE[kind](words, data, output, changed, changed_output)


def _reading(time, received, value, suspect):
    return {"time": time, "received": received, "value": value, "suspect": suspect}


def _end(data):
    return data["start"] + data["width"] * data["count"]


def _odd_value(data, rng):
    """A value just outside those of the input."""
    values = [reading["value"] for reading in data["readings"]] or [0]
    return rng.choice((max(-LARGEST, min(values) - rng.randint(1, 9)), min(LARGEST, max(values) + rng.randint(1, 9))))


def _fresh_time(data, rng, taken):
    """A time inside the intervals that no reading has, often the last second of an interval, or None."""
    for _ in range(20):
        end = data["start"] + data["width"] * rng.randint(1, data["count"])
        time = end if rng.random() < 0.6 else end - rng.randint(0, data["width"] - 1)
        if time <= LATEST and time not in taken:
            return time
    return None


# Kind 3, a new order and items added that must have no effect; the output stays the same.
# - "`readings` is in no particular order": a new order, except among readings of the same `time`.
# - `received` only ranks readings of the same `time`: all those of one time are received later by the same amount.
# - "Readings that fall in none of the `count` intervals are ignored", and an interval "excludes the second at which it begins":
#   readings at `start`, before it, and after the last interval.
# - "only the one with the highest `received` is used": a resend with a lower `received`; "the one that comes first in
#   `readings` is used": one with the same `received`, further back.
# - "Suspect readings are removed after this selection": a suspect reading at a new time, alone or with a lower-ranked one.
def _noise(data, rng):
    early, late = [], []
    room = MOST - len(data["readings"])

    def put(time, received, suspect, last=False):
        nonlocal room
        if room > 0 and 0 <= time <= received <= LATEST:
            room -= 1
            (late if last or rng.random() < 0.5 else early).append(_reading(time, received, _odd_value(data, rng), suspect))

    start, end, width = data["start"], _end(data), data["width"]
    newest, doubtful = {}, set()
    for reading in data["readings"]:
        newest[reading["time"]] = max(reading["received"], newest.get(reading["time"], 0))
        if reading["suspect"]:
            doubtful.add(reading["time"])

    put(start, min(LATEST, start + rng.randint(0, width)), False)
    put(end + 1, min(LATEST, end + 1 + rng.randint(0, 5)), False)
    taken = set(newest)
    for paired in True, False:
        time = _fresh_time(data, rng, taken)
        if time is not None:
            taken.add(time)
            if not paired:
                put(time, time, True)
            elif time < LATEST and room >= 2:
                put(time, time + 1, True)
                put(time, time, False)
    inside = sorted(time for time in newest if start < time <= end)
    for time in rng.sample(inside, min(4, len(inside))):
        if newest[time] > time:
            put(time, rng.randint(time, newest[time] - 1), time not in doubtful and rng.random() < 0.5)
        if rng.random() < 0.6:
            put(time, newest[time], time not in doubtful and rng.random() < 0.5, last=True)
    if start:
        put(rng.randint(max(0, start - width), start - 1), start + width if start + width <= LATEST else LATEST, False)

    readings = [dict(reading) for reading in early + data["readings"] + late]
    latest = {}
    for reading in readings:
        latest[reading["time"]] = max(reading["received"], latest.get(reading["time"], 0))
    later = {time: rng.randint(0, min(2 * width, LATEST - received)) for time, received in latest.items()}
    for reading in readings:
        reading["received"] += later[reading["time"]]
    queues = {}
    for reading in readings:
        queues.setdefault(reading["time"], []).append(reading)
    order = [reading["time"] for reading in readings]
    rng.shuffle(order)
    heads = {time: iter(queue) for time, queue in queues.items()}
    return "noise", {**data, "readings": [next(heads[time]) for time in order]}


def _compare_noise(words, data, output, changed, changed_output):
    if output != changed_output:
        return "readings without effect, or their order, changed the output"


# Kind 3, items added whose effect the spec states. Intervals are added at both ends; readings that were ignored there are taken
# out. The old intervals stay as they were.
# - In front, without readings: "neither do intervals before the first one with readings" have a value, "The alarm is off
#   before the first interval".
# - Behind, by _tail: each entry is (values of its readings, the value and the alarm that the spec states for it).
def _tail(data):
    on, off, limit = data["alarm_on"], data["alarm_off"], data["max_fill"]
    # "the lower of the two middle values"; "turns on in an interval whose value is at or above `alarm_on`"
    added = [([on, min(LARGEST, on + 5)] if data["width"] > 1 else [on], on, True)]
    # "At most `max_fill` intervals in a row are filled. Any further intervals [...] have no value"; the alarm stays on
    for i in range(limit + 1 if limit <= 5 else 2):
        added.append(([], on if i < limit else None, True))
    # "stays on until an interval whose value is below `alarm_off`"
    added.append(([off], off, True))
    if off > -LARGEST:
        added.append(([off - 1], off - 1, False))
        # "it is off from that interval on, until it turns on again"
        if on > off:
            added.append(([on - 1], on - 1, False))
    return added


def _extend(data, rng):
    start, end, width = data["start"], _end(data), data["width"]
    behind = min(len(_tail(data)), 100 - data["count"], max(0, LATEST - end) // width)
    if len(data["readings"]) > MOST - 5:
        behind = 0
    front = min(rng.randint(0 if behind else 1, 2), 100 - data["count"] - behind, start // width)
    if not front and not behind:
        return None
    new_start, new_end = start - front * width, end + behind * width
    readings = [dict(reading) for reading in data["readings"]
                if not (new_start < reading["time"] <= start or end < reading["time"] <= new_end)]
    for i, (values, _, _) in enumerate(_tail(data)[:behind]):
        for time, value in zip((end + (i + 1) * width, end + i * width + 1), values):
            readings.insert(rng.randint(0, len(readings)), _reading(time, time, value, False))
    return "extend", {**data, "readings": readings, "start": new_start, "count": front + data["count"] + behind}


def _compare_extend(words, data, output, changed, changed_output):
    front = (data["start"] - changed["start"]) // data["width"]
    rows, old = changed_output["intervals"], output["intervals"]
    if any(row["readings"] or row["value"] is not None or row["alarm"] for row in rows[:front]):
        return "an empty interval added in front has readings, a value or an alarm"
    if rows[front:front + len(old)] != old:
        return "intervals added at the ends changed the old ones"
    for row, (values, value, alarm) in zip(rows[front + len(old):], _tail(data)):
        if row["readings"] != len(values) or row["value"] != value or row["alarm"] is not alarm:
            return f"an interval added behind, with the values {values}, is not as the spec states"


# Kind 3, a scale and a shift. Times, `start` and `width` are multiplied and shifted, and so are the labels; values and alarm
# limits are multiplied and shifted, and so are the values and the summary.
# - Between two old seconds there are now new ones: readings move back by less than one old second. An interval "includes the
#   second at which it ends and excludes the second at which it begins", so each stays in its interval.
# - In the same way both alarm limits move down by less than one old step: "at or above `alarm_on`" and "below `alarm_off`"
#   hold for the same values.
# - `max_fill` changes. "At most `max_fill` intervals in a row are filled": where the limit is reached, the number of filled
#   intervals changes by as much as the limit. "Filled intervals [...] are left out" of the summary, and they don't move the
#   alarm, as they repeat a value.
def _stretch(data, rng):
    readings = data["readings"]
    moments = [data["start"], *(r["time"] for r in readings), *(r["received"] for r in readings)]
    by, back = rng.randint(2, 4), 0
    if max(moments) * by + by <= LATEST and data["width"] * by <= 86400:
        back = rng.randint(1, by - 1)
        shift = rng.randint(back, min(1000, LATEST - max(moments) * by))
    else:
        by = 1
        shift = rng.randint(max(-1000, -min(moments)), min(1000, LATEST - max(moments)))

    amounts = [data["alarm_on"], data["alarm_off"], *(r["value"] for r in readings)]
    times, down = rng.randint(2, 4), 1
    if max(amounts) * times > LARGEST or min(amounts) * times - times < -LARGEST:
        times, down = 1, 0
    down = rng.randint(1, times - 1) if down else 0
    lowest, highest = -LARGEST - (min(amounts) * times - down), LARGEST - max(amounts) * times
    plus = rng.randint(max(-100, lowest), min(100, highest))
    if rng.random() < 0.4:
        plus = min(highest, max(lowest, -times * rng.choice(amounts)))

    limit = data["max_fill"]
    new_limit = 0 if limit and rng.random() < 0.6 else rng.choice([m for m in range(5) if m != limit])
    return f"stretch {by} {shift} {times} {plus}", {
        **data,
        "readings": [_reading(r["time"] * by - back + shift, r["received"] * by + shift, r["value"] * times + plus, r["suspect"])
                     for r in readings],
        "start": data["start"] * by + shift, "width": data["width"] * by, "max_fill": new_limit,
        "alarm_on": data["alarm_on"] * times - down + plus, "alarm_off": data["alarm_off"] * times - down + plus}


def _compare_stretch(words, data, output, changed, changed_output):
    by, shift, times, plus = map(int, words)
    old, new = output["intervals"], changed_output["intervals"]
    for i, (a, b) in enumerate(zip(old, new)):
        if b["label"] != a["label"] * by + shift:
            return f"interval {i}: the label did not move with the times"
        if b["readings"] != a["readings"]:
            return f"interval {i}: the number of readings changed with the scale"
        if b["alarm"] is not a["alarm"]:
            return f"interval {i}: the alarm changed with the scale or the limit on filling"
        if a["value"] is not None and b["value"] is not None and b["value"] != a["value"] * times + plus:
            return f"interval {i}: the value did not move with the values"
    if output["summary"] is not None and changed_output["summary"] != output["summary"] * times + plus:
        return "the summary did not move with the values, or changed with the limit on filling"

    more = changed["max_fill"] - data["max_fill"]
    few, many = (old, new) if more > 0 else (new, old)
    i = 0
    while i < len(old):
        if old[i]["readings"]:
            i += 1
            continue
        first = i
        while i < len(old) and not old[i]["readings"]:
            i += 1
        if first:
            low, high = (sum(row["value"] is not None for row in rows[first:i]) for rows in (few, many))
            if high < i - first and high - low != abs(more) or not 0 <= high - low <= abs(more):
                return f"intervals {first} to {i - 1}: the filled ones did not change by as much as max_fill"


# Kind 3, other settings, which touch only the field that they are for.
# - `percentile`: where the position, "rounded up to a whole number", stays the same, so does the summary; a higher percentile
#   never gives a lower one. At 1 it is the lowest value ("the lowest value has position 1"; there are at most 100), at 100
#   the highest.
# - latch: `alarm_off` goes down until no value is below it. "Once on, it stays on until an interval whose value is below
#   `alarm_off`": on from the first interval in which it was on.
# - never: `alarm_on` goes above every value, so it never turns on.
# - always: both limits go to the lowest value, so it turns on in the first interval with readings and stays on.
def _settings(data, rng):
    percentile, values = data["percentile"], [reading["value"] for reading in data["readings"]]
    new = rng.choice((percentile - 1, percentile - 1, percentile - 1, percentile - rng.randint(2, 12), 1, 1, 100,
                      rng.randint(1, 100)))
    changed = {**data, "readings": [dict(reading) for reading in data["readings"]], "percentile": max(1, new)}
    lowest, highest = min(values, default=0), max(values, default=0)
    mode = rng.choice(("latch", "latch", "latch", "never", "always"))
    if mode == "never" and highest == LARGEST:
        mode = "latch"
    if mode == "latch":
        changed["alarm_off"] = min(data["alarm_off"], lowest)
    elif mode == "never":
        changed["alarm_on"] = max(data["alarm_on"], highest + 1)
    else:
        changed["alarm_on"] = changed["alarm_off"] = lowest
    return f"settings {mode}", changed


def _compare_settings(words, data, output, changed, changed_output):
    seen = False
    for i, (a, b) in enumerate(zip(output["intervals"], changed_output["intervals"])):
        if any(a[key] != b[key] for key in ("label", "readings", "value")):
            return f"interval {i} changed with the alarm limits or the percentile"
        seen = seen or (a["alarm"] if words[0] == "latch" else words[0] == "always" and a["readings"] > 0)
        if b["alarm"] is not seen:
            return f"interval {i}: the alarm does not follow the change of its limits ({words[0]})"

    old, new = output["summary"], changed_output["summary"]
    if old is None or new is None:
        return None if old is new else "only one of the two summaries is null"
    p, q = data["percentile"], changed["percentile"]
    measured = [row["value"] for row in output["intervals"] if row["readings"]]
    if (p * len(measured) + 99) // 100 == (q * len(measured) + 99) // 100 and old != new:
        return "the summary changed although its position is the same"
    if (q - p) * (new - old) < 0:
        return "the summary moved against the percentile"
    if q == 1 and any(value < new for value in measured) or q == 100 and any(value > new for value in measured):
        return "the summary at percentile 1 or 100 is not at the end of the values"


# Kind 3, an item added: a reading at a new time, above or below all others, with a suspect one of the same time that has a
# lower `received` and so isn't used. Its interval "includes the second at which it ends" and counts one reading more; no other
# count changes, nor any value of another interval with readings, nor anything before it.
# - "With an even number of readings, the median is the lower of the two middle values": one more at the top of an odd number,
#   or at the bottom of an even number, leaves the value and so everything else. Otherwise the value can only move towards it.
# - In an interval without readings it is the only one, so it is the value.
def _add(data, rng):
    time = _fresh_time(data, rng, {reading["time"] for reading in data["readings"]})
    if time is None or len(data["readings"]) > MOST - 2:
        return None
    values = [reading["value"] for reading in data["readings"]] or [0]
    top = rng.random() < 0.5
    value = min(LARGEST, max(values) + rng.randint(1, 9)) if top else max(-LARGEST, min(values) - rng.randint(1, 9))
    readings = [dict(reading) for reading in data["readings"]]
    readings.insert(rng.randint(0, len(readings)), _reading(time, min(LATEST, time + 3), value, False))
    if time + 3 <= LATEST:
        readings.insert(rng.randint(0, len(readings)), _reading(time, time + 1, value, True))
    return f"add {time} {value} {'top' if top else 'bottom'}", {**data, "readings": readings}


def _compare_add(words, data, output, changed, changed_output):
    time, value, top = int(words[0]), int(words[1]), words[2] == "top"
    old, new = output["intervals"], changed_output["intervals"]
    place = next((i for i, row in enumerate(old) if time <= row["label"]), None)
    if place is None:
        return "no interval ends at or after a time inside the intervals"
    if new[:place] != old[:place]:
        return "a reading added changed an interval before its own"
    for i, (a, b) in enumerate(zip(old, new)):
        if b["label"] != a["label"] or b["readings"] != a["readings"] + (i == place):
            return f"interval {i}: a reading added at {time} is not counted once, in its own interval"
        if i != place and a["readings"] and a["value"] != b["value"]:
            return f"interval {i}: a reading added to another interval changed the value"
    n, was, now = old[place]["readings"], old[place]["value"], new[place]["value"]
    if not n:
        return None if now == value else "the only reading of an interval is not its value"
    if n % 2 == top:
        rest = [{**row, "readings": 0} for row in old], [{**row, "readings": 0} for row in new]
        if rest[0] != rest[1] or output["summary"] != changed_output["summary"]:
            return "a reading added at the outer end of an interval changed more than its count"
    elif now < was if top else now > was:
        return "the median moved away from the reading added"


COMPARE = {"noise": _compare_noise, "extend": _compare_extend, "stretch": _compare_stretch, "settings": _compare_settings,
           "add": _compare_add}
