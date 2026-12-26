"""What must hold for any right answer to spec.md, without a reference answer. The kinds 1, 2 and 3 are those of BRIEF.md."""
import math
from datetime import date, datetime, timedelta

OFFSETS = [0, 0, 60, -60, 330, 345, -210, -30, 30, 540, -480, -300, 840, -720, 765]
# On UTC days in this range, a local time with any allowed offset is still in the years 2000 to 2099.
SAFE_FIRST, SAFE_LAST = date(2000, 1, 2).toordinal(), date(2099, 12, 30).toordinal()
MAX_EVENTS = MAX_DAYS = 100


def check(data, output):
    # Kind 1. "A list with one entry per calendar day from first_day to last_day, both included."
    first, last = _range(data)
    if type(output) is not list:
        return "the output is not a list"
    if len(output) != last - first + 1:
        return f"{len(output)} entries for {last - first + 1} days"
    # Kind 1. "Each entry is a number or null."
    for i, entry in enumerate(output):
        if entry is not None and (type(entry) not in (int, float) or not math.isfinite(entry)):
            return f"entry {i} is neither a number nor null"
    # Kind 1, a bound. An entry that is a number needs an event of its own day, and two earlier days with events.
    numbers = sum(entry is not None for entry in output)
    if numbers > max(0, len(data["events"]) - 2):
        return f"{numbers} entries are numbers, with only {len(data['events'])} events"
    return None


def changes(data, rng):
    replayed = _replay(data, rng)
    made = [replayed] if replayed else [_twins(data, rng), _swap(data, rng)]
    return [change for change in (*made, _same(data, rng)) if change]


def compare(name, data, output, changed, changed_output):
    kind, *details = name.split()
    return {"replay": _compare_replay, "twins": _compare_twins, "swap": _compare_swap, "same": _compare_same}[kind](
        details, data, output, changed_output)


# --- replay ---
# One day's baseline is laid out again and again, `lookback` + 1 days apart, so that no copy reaches into another. In each
# copy the totals stand on other days of the window, and all totals of the input are moved by one constant. The day after
# each copy is its scored day. What it gets is its role:
#   member   one of the baseline's own totals, each of them in turn
#   own      the total it had in `data`
#   nothing  no events
#   short    a total, but its baseline keeps at most one total
#   equal    a total, but its baseline's totals are all made equal

def _replay(data, rng):
    first, last = _range(data)
    lookback, totals = data["lookback"], _totals(data)
    room = (MAX_DAYS - 1) // (lookback + 1) + 1
    options = []
    for day in range(first, last + 1):
        baseline = _window(totals, day, lookback)
        if 3 <= len(baseline) <= room and len(set(baseline)) > 1:
            options.append((day, baseline))
    options = [option for option in options if option[0] in totals] or options
    rng.shuffle(options)
    for day, baseline in options[:5]:
        moved = rng.choice([0, -rng.choice(baseline), rng.randint(-20, 20)])
        baseline = [total + moved for total in baseline]
        own = totals[day] + moved if day in totals else None
        extras = ["nothing", "short", "equal"]
        rng.shuffle(extras)
        if own is not None:
            extras.insert(0, "own")
        blocks = [("member", baseline, total) for total in baseline]
        if _cost(blocks) > MAX_EVENTS:
            continue
        for role in extras:
            block = _block(role, baseline, own, lookback, rng)
            if len(blocks) < room and _cost([*blocks, block]) <= MAX_EVENTS:
                blocks.append(block)
        rng.shuffle(blocks)
        return _lay_out(blocks, day - first, lookback, rng)
    return None


def _block(role, baseline, own, lookback, rng):
    if role == "own":
        return role, baseline, own
    if role == "nothing":
        return role, baseline, None
    total = rng.choice(baseline) + rng.randint(1, 9)
    if role == "short":
        return role, rng.sample(baseline, rng.choice([0, 1, 1, 1])), total
    return role, [rng.choice(baseline)] * rng.randint(2, len(baseline)), total


def _cost(blocks):
    """Events needed when a total takes as few as it can, and a total of 0 takes one."""
    return sum(max(1, math.ceil(abs(total) / 100))
               for _, baseline, scored in blocks for total in [*baseline, *([] if scored is None else [scored])])


def _lay_out(blocks, index, lookback, rng):
    step = lookback + 1
    length = (len(blocks) - 1) * step + 1
    start = rng.randint(SAFE_FIRST + lookback, SAFE_LAST - length)
    spare, events = MAX_EVENTS - _cost(blocks), []
    for b, (_, baseline, scored) in enumerate(blocks):
        day = start + b * step
        inner = rng.sample(range(1, lookback + 1), len(baseline))
        if inner and lookback not in inner:
            inner[rng.randrange(len(inner))] = lookback
        placed = [(day - back, total) for back, total in zip(inner, baseline)]
        if scored is not None:
            placed.append((day, scored))
        for where, total in placed:
            values = []
            while abs(total) > 100:
                values.append(100 if total > 0 else -100)
                total -= values[-1]
            values.append(total)
            if spare and rng.random() < 0.4:
                spare -= 1
                value = values.pop()
                values += [value // 2] * 2 if value % 2 == 0 and rng.random() < 0.6 else _split(value, rng)
            at, one_time = _at(where, rng), rng.random() < 0.5
            events += [{"at": at if one_time else _at(where, rng), "value": value} for value in values]
    rng.shuffle(events)
    roles = ",".join(role for role, _, _ in blocks)
    return f"replay {index} {step} {roles}", _input(events, start, start + length - 1, lookback)


def _compare_replay(details, data, output, changed_output):
    index, step, roles = int(details[0]), int(details[1]), details[2].split(",")
    members = []
    for b, role in enumerate(roles):
        entry = changed_output[b * step]
        if role == "member":
            members.append(entry)
        # Kind 3. Moving every total by one constant, and the baseline's totals to other days of the window, has no effect:
        # the entry depends on differences to the mean and on the totals of the window, not on their order.
        elif role == "own":
            if not _equal(entry, output[index]):
                return f"day {index} went from {output[index]} to {entry} when its baseline was laid out again"
        # Kind 3. The day lost all its events, or its baseline all totals but one, or the baseline's totals were made equal:
        # "The entry is null if d has no events, if its baseline has fewer than 2 totals, or if all totals are equal".
        elif entry is not None:
            return f"the entry is {entry} after the change '{role}', which must make it null"
    # Kind 2. Scored in turn against the baseline they form, n totals that are not all equal have scores that add up to 0
    # (differences to the mean), with squares that add up to n - 1 (the denominator of the sample standard deviation).
    if None in members:
        return "a total of an unequal baseline has the entry null against that baseline"
    n = len(members)
    if abs(sum(members)) > 1e-4 * n:
        return f"the scores of a baseline's own {n} totals add up to {sum(members)}, not 0"
    if abs(sum(entry * entry for entry in members) - (n - 1)) > 1e-4 * n:
        return f"the squared scores of a baseline's own {n} totals add up to {sum(e * e for e in members)}, not {n - 1}"
    return None


# --- twins ---
# The window is made twice as long, and the added half gets a copy of each day of the old one.

def _twins(data, rng):
    first, last = _range(data)
    lookback, totals = data["lookback"], _totals(data)
    if lookback > 30:
        return None
    by_day = _by_day(data)
    options = []
    for day in range(first, last + 1):
        window = [d for d in range(day - lookback, day) if d in totals]
        size = 2 * sum(len(by_day[d]) for d in window) + len(by_day.get(day, []))
        if day in totals and len({totals[d] for d in window}) > 1 and size <= MAX_EVENTS \
                and day - 2 * lookback >= SAFE_FIRST and day <= SAFE_LAST:
            options.append((day, window))
    if not options:
        return None
    day, window = rng.choice(options)
    events = [{"at": _at(d - away, rng), "value": event["value"]}
              for d in window for away in (0, lookback) for event in by_day[d]]
    events += [dict(event) for event in by_day[day]]
    rng.shuffle(events)
    return f"twins {day - first} {len(window)}", _input(events, first, last, 2 * lookback)


def _compare_twins(details, data, output, changed_output):
    # Kind 3. With a twin for each of the n totals, the mean stays and the sum of squared differences doubles, while the
    # denominator goes from n - 1 to 2n - 1. So the entry is scaled by a factor that depends on n alone.
    index, n = map(int, details)
    before, after = output[index], changed_output[index]
    if before is None or after is None:
        return f"day {index} has the entry null, though its baseline has unequal totals"
    if not _equal(before * math.sqrt((2 * n - 1) / (2 * n - 2)), after):
        return f"day {index} went from {before} to {after} when each of its {n} baseline totals got a twin"
    return None


# --- swap ---
# Two days exchange all their events. One is the earliest day of some scored day's window, the other is later in it.

def _swap(data, rng):
    first, last = _range(data)
    lookback, totals = data["lookback"], _totals(data)
    options = []
    for day in range(first, last + 1):
        a = day - lookback
        others = [b for b in range(a + 1, day) if totals.get(a) != totals.get(b)]
        if day in totals and others and a >= SAFE_FIRST and day <= SAFE_LAST:
            options.append((a, others))
    if not options:
        return None
    a, others = rng.choice(options)
    b = rng.choice([others[-1], rng.choice(others)])
    events = []
    for event in data["events"]:
        day = _utc(event["at"]).toordinal()
        events.append({"at": _at(a + b - day, rng), "value": event["value"]} if day in (a, b) else dict(event))
    return f"swap {a - first} {b - first}", _input(events, first, last, lookback)


def _compare_swap(details, data, output, changed_output):
    # Kind 3. A baseline that holds both days has the same totals as before, and one that holds neither is untouched.
    a, b = map(int, details)
    lookback = data["lookback"]
    for day, (before, after) in enumerate(zip(output, changed_output)):
        if day not in (a, b) and (day - lookback <= a < day) == (day - lookback <= b < day) and not _equal(before, after):
            return f"day {day} went from {before} to {after} when days {a} and {b} exchanged their events"
    return None


# --- same ---
# Several changes at once, none of which may change the entry of a day asked for both times, except for its sign:
#   the order of events; the offset an event is written with, and its time within its UTC day; one event as two with the
#   same sum; all dates moved by the same number of days; first_day or last_day moved; events added that no compared day
#   can see, being before its window or after it; all values multiplied by one factor; one constant added to the total of
#   every day that has events.

def _same(data, rng):
    first, last = _range(data)
    lookback = data["lookback"]
    length = last - first + 1
    skip = rng.choice([0, rng.randint(0, min(3, length - 1)), -rng.randint(0, 2)])
    new_first, new_last = first + skip, last + rng.choice([0, rng.randint(0, 2), -rng.randint(0, 2)])
    if not (new_first <= new_last and new_last - new_first < MAX_DAYS and max(first, new_first) <= min(last, new_last)
            and SAFE_FIRST <= new_first and new_last <= SAFE_LAST):
        skip, new_first, new_last = 0, first, last

    size = max((abs(event["value"]) for event in data["events"]), default=0)
    factor = rng.choice([k for k in (1, -1, 2, -2, 3, -3, 7, -7) if abs(k) * size <= 100])
    events = [(_utc(event["at"]).toordinal(), event["value"] * factor, event["at"]) for event in data["events"]]

    totals = {}
    for day, value, _ in events:
        totals[day] = totals.get(day, 0) + value
    if totals and len(events) + len(totals) <= MAX_EVENTS and all(SAFE_FIRST <= day <= SAFE_LAST for day in totals):
        constant = rng.choice([-rng.choice(list(totals.values())), rng.randint(-50, 50)])
        constant = max(-100, min(100, constant)) or 13
        events += [(day, constant, None) for day in totals]

    for day in (max(first, new_first) - lookback - 1, min(last, new_last) + 1):
        if SAFE_FIRST <= day <= SAFE_LAST and len(events) < MAX_EVENTS:
            events.append((day, rng.choice([-1, 1]) * rng.randint(30, 100), None))

    for i in rng.sample(range(len(events)), len(events)):
        day, value, at = events[i]
        if len(events) < MAX_EVENTS and rng.random() < 0.3 and SAFE_FIRST <= day <= SAFE_LAST:
            one, other = _split(value, rng)
            events[i] = day, one, at
            events.append((day, other, None))

    days = [new_first, new_last, *(day for day, _, _ in events)]
    low, high = SAFE_FIRST - min(days), SAFE_LAST - max(days)
    move = rng.choice([rng.randint(low, high), max(low, min(high, rng.randint(-40, 40)))]) if low <= high else 0
    written = [{"at": _at(day + move, rng) if SAFE_FIRST <= day + move <= SAFE_LAST else at, "value": value}
               for day, value, at in events]
    rng.shuffle(written)
    return f"same {skip} {'-' if factor < 0 else '+'}", _input(written, new_first + move, new_last + move, lookback)


def _compare_same(details, data, output, changed_output):
    # Kind 3. "The UTC time is the local time minus the offset", "a day's total is the sum of value over its events", and
    # the baseline is "the lookback calendar days just before d", whatever first_day is. A constant added to all totals
    # leaves differences to the mean alone, and a factor cancels out of the quotient, except for its sign.
    skip, sign = int(details[0]), -1 if details[1] == "-" else 1
    for i, after in enumerate(changed_output):
        if 0 <= i + skip < len(output):
            before = output[i + skip]
            if not _equal(before if before is None else sign * before, after):
                return f"day {i + skip} went from {before} to {after} (sign {sign}) under changes without effect"
    return None


# --- helpers ---

def _equal(a, b):
    """Whether two entries can both be accepted for one exact value, with some slack."""
    if a is None or b is None:
        return a is b
    return abs(a - b) <= 5e-6 * max(1, abs(a), abs(b))


def _range(data):
    return date.fromisoformat(data["first_day"]).toordinal(), date.fromisoformat(data["last_day"]).toordinal()


def _utc(at):
    local = datetime.fromisoformat(at[:19])
    if at[19:] == "Z":
        return local
    minutes = int(at[20:22]) * 60 + int(at[23:25])
    return local - timedelta(minutes=-minutes if at[19] == "-" else minutes)


def _by_day(data):
    days = {}
    for event in data["events"]:
        days.setdefault(_utc(event["at"]).toordinal(), []).append(event)
    return days


def _totals(data):
    """Only for choosing a change, and for knowing which one was made."""
    return {day: sum(event["value"] for event in events) for day, events in _by_day(data).items()}


def _window(totals, day, lookback):
    return [totals[d] for d in range(day - lookback, day) if d in totals]


def _split(value, rng):
    one = rng.randint(max(-100, value - 100), min(100, value + 100))
    return [one, value - one]


def _at(day, rng):
    """Some way to write a time on this UTC day."""
    second = rng.choice([0, 86399, rng.randint(0, 3600), rng.randint(82800, 86399), rng.randint(0, 86399)])
    offset = rng.choice(OFFSETS)
    local = datetime.fromordinal(day) + timedelta(seconds=second, minutes=offset)
    if offset == 0:
        return local.isoformat() + rng.choice(["Z", "Z", "+00:00"])
    return f"{local.isoformat()}{'-' if offset < 0 else '+'}{abs(offset) // 60:02}:{abs(offset) % 60:02}"


def _input(events, first, last, lookback):
    return {"events": events, "first_day": date.fromordinal(first).isoformat(),
            "last_day": date.fromordinal(last).isoformat(), "lookback": lookback}
