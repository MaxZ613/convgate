"""What must hold for every right plan. Kinds: 1 a plain fact, 2 a conserved total, 3 the effect of a known change."""
from string import ascii_lowercase

LISTS = ("runs", "skipped", "put_off")


# ---------------------------------------------------------------- helpers

def _histories(output):
    """{zone: [(day, what, length or None, day of the watering before or 0)]}, read off a plan."""
    found, last = {}, {}
    for entry in output:
        day = entry["day"]
        turns = [(r["zone"], "run", r["end"] - r["start"]) for r in entry["runs"]]
        turns += [(name, "skip", None) for name in entry["skipped"]]
        turns += [(name, "put", None) for name in entry["put_off"]]
        for name, what, length in turns:
            found.setdefault(name, []).append((day, what, length, last.get(name, 0)))
            if what != "put":
                last[name] = day
    return found


def _statuses(output):
    return [entry["status"] for entry in output]


def _copy(data, **new):
    return {**data, "rain": list(data["rain"]), "off_days": list(data["off_days"]),
            "zones": [dict(z) for z in data["zones"]], **new}


def _heavy(data):
    return [day for day, mm in enumerate(data["rain"], 1) if mm >= data["rain_limit"]]


# ---------------------------------------------------------------- facts about one plan

def check(data, output):
    return (_shape(data, output) or _days(data, output) or _room(data, output) or _lengths(data, output)
            or _spacing(data, output) or _order(data, output) or _twins(data, output))


def _shape(data, output):
    # Kind 1 (shape, names, no repeats). Output: one entry per day, exactly the keys shown, integers, known names;
    # a zone has at most one turn a day.
    if type(output) is not list or len(output) != len(data["rain"]):
        return "the output is not a list with one entry per day"
    names = {z["name"] for z in data["zones"]}
    for day, entry in enumerate(output, 1):
        if type(entry) is not dict or set(entry) != {"day", "status", *LISTS}:
            return f"entry {day} doesn't have exactly the keys shown"
        if type(entry["day"]) is not int or entry["day"] != day:
            return f"entry {day} has the day {entry['day']!r}"
        if entry["status"] not in ("open", "off", "rain"):
            return f"day {day}: unknown status"
        if any(type(entry[key]) is not list for key in LISTS):
            return f"day {day}: runs, skipped and put_off must be lists"
        for run in entry["runs"]:
            if type(run) is not dict or set(run) != {"zone", "start", "end"}:
                return f"day {day}: a run doesn't have exactly the keys shown"
            if type(run["start"]) is not int or type(run["end"]) is not int:
                return f"day {day}: a time is not an integer"
        turns = [r["zone"] for r in entry["runs"]] + entry["skipped"] + entry["put_off"]
        if any(type(name) is not str or name not in names for name in turns):
            return f"day {day}: unknown zone"
        if len(set(turns)) != len(turns):
            return f"day {day}: a zone is named twice"
    return None


def _days(data, output):
    off, heavy = set(data["off_days"]), _heavy(data)
    for entry in output:
        day, status = entry["day"], entry["status"]
        # Kind 1 (shape). Output: on days that are not open, the three lists are empty.
        if status != "open" and any(entry[key] for key in LISTS):
            return f"day {day} is not open but has zones"
        # Kind 1 (against the input). Days without watering: nothing is watered on an off day.
        if day in off and any(entry[key] for key in LISTS):
            return f"day {day} is an off day but has zones"
        # Kind 1 (against the input). Output: `rain` is for the other days without watering, never for an off day.
        if status == "rain" and day in off:
            return f"day {day} is an off day but has the status rain"
        # Kind 1 (against the input). Output: `off` is the status of off days.
        if status == "off" and day not in off:
            return f"day {day} is not an off day"
        # Kind 1 (bound). Days without watering: a rain stop starts with a rain day.
        if status == "rain" and not (heavy and heavy[0] <= day):
            return f"day {day} has the status rain before any rain day"
    return None


def _room(data, output):
    flow = {z["name"]: z["flow"] for z in data["zones"]}
    for entry in output:
        day, placed = entry["day"], []
        for run in entry["runs"]:
            start, end = run["start"], run["end"]
            # Kind 1 (bounds). Start times: not before `open`; no run ends after `close`.
            if start < data["open"] or end > data["close"]:
                return f"day {day}: {run['zone']} runs outside the opening time"
            # Kind 1 (order). Start times: not before the start of any zone already placed on that day.
            if placed and start < placed[-1]["start"]:
                return f"day {day}: {run['zone']} starts before a zone placed earlier"
            # Kind 1 (a time that occurs in the output). Start times: after the start of the zone placed before it, a zone
            # waits only for another one to end.
            if placed and start not in {placed[-1]["start"], *(p["end"] for p in placed)}:
                return f"day {day}: {run['zone']} starts at a minute at which nothing changes"
            placed.append(run)
            running = [p["zone"] for p in placed if p["end"] > start]
            # Kind 1 (bound). Start times: never more than `max_zones` zones at once.
            if len(running) > data["max_zones"]:
                return f"day {day}: too many zones at minute {start}"
            # Kind 1 (bound). Start times: never more than `max_flow` together.
            if sum(flow[name] for name in running) > data["max_flow"]:
                return f"day {day}: too much water at minute {start}"
    return None


def _lengths(data, output):
    zones = {z["name"]: z for z in data["zones"]}
    for name, turns in _histories(output).items():
        zone = zones[name]
        full = zone["minutes"] * data["percent"]  # in hundredths of a minute
        lengths = {length for _, what, length, _ in turns if what == "run"}
        # Kind 1 (bound). Run time: a result below `min_run` is skipped, so no run is shorter.
        if any(length < data["min_run"] for length in lengths):
            return f"{name} has a run shorter than min_run"
        # Kind 1 (upper bound). Run time: rain only shortens the run, and rounding up adds less than a minute.
        if not zone["covered"] and any(length * 100 >= full + 100 for length in lengths):
            return f"{name} runs longer than its seasonal minutes"
        if zone["covered"]:
            # Kind 1 (lower bound). Run time: rounded up, and rain takes nothing from a covered zone.
            if any(length * 100 < full for length in lengths):
                return f"{name} is covered but runs shorter than its seasonal minutes"
            # Kind 1 (bound). Run time: a covered zone is skipped only if its seasonal minutes are below `min_run`.
            if full >= 100 * data["min_run"] and any(what == "skip" for _, what, _, _ in turns):
                return f"{name} is covered and long enough but was skipped"
        if zone["covered"] or data["minutes_per_mm"] == 0:
            # Kind 1 (the output alone). Run time: without a deduction for rain it is the same on every day.
            if len(lengths) > 1 or len({what == "skip" for _, what, _, _ in turns}) > 1:
                return f"{name} doesn't depend on rain but its run time changes"
    return None


def _spacing(data, output):
    zones = {z["name"]: z for z in data["zones"]}
    histories = _histories(output)
    for name, turns in histories.items():
        # Kind 1 (bound). Due zones: not due before `first_due`.
        if turns[0][0] < zones[name]["first_due"]:
            return f"{name} has a turn before it is first due"
        # Kind 1 (bound). Due zones: not due again sooner than `interval` days after a watering (a skip counts as one).
        for day, _, _, last in turns:
            if last and day - last < zones[name]["interval"]:
                return f"{name} has a turn on day {day}, too soon after day {last}"
    # Kind 2 (conserved between days). Due zones: a zone that is put off stays due, so it has a turn on the next open day.
    waiting = []
    for entry in output:
        if entry["status"] == "open":
            turns = {r["zone"] for r in entry["runs"]} | set(entry["skipped"]) | set(entry["put_off"])
            for name in waiting:
                if name not in turns:
                    return f"{name} was put off and is missing on day {entry['day']}"
            waiting = entry["put_off"]
    return None


def _order(data, output):
    place = {z["name"]: i for i, z in enumerate(data["zones"])}
    last = {}
    for entry in output:
        day = entry["day"]
        # Kind 1 (order). Output: `skipped` is in the order of `zones`.
        if [place[n] for n in entry["skipped"]] != sorted(place[n] for n in entry["skipped"]):
            return f"day {day}: skipped is not in the order of zones"
        runs = [(r["zone"], r["end"] - r["start"]) for r in entry["runs"]]
        for turns in (runs, [(name, None) for name in entry["put_off"]]):
            for j, (later, later_length) in enumerate(turns):
                for earlier, length in turns[:j]:
                    if last.get(earlier) != last.get(later):
                        continue
                    # Kind 1 (order). Order: due since the earliest day first. Of two zones never watered so far that is
                    # the lower `first_due`, of two last watered on the same day the lower `interval`.
                    field = "interval" if earlier in last else "first_due"
                    since = [data["zones"][place[name]][field] for name in (earlier, later)]
                    if since[0] > since[1]:
                        return f"day {day}: {later} has been due for longer than {earlier}"
                    # Kind 1 (order). Order: of zones due since the same day the longer run first, then as in `zones`.
                    if since[0] == since[1] and length is not None and (
                            length < later_length or length == later_length and place[earlier] > place[later]):
                        return f"day {day}: {later} comes before {earlier}"
        for name in [name for name, _ in runs] + entry["skipped"]:
            last[name] = day
    return None


def _twins(data, output):
    # Kind 1 (order). Order: zones with the same settings have their turns in the order of `zones` for as long as they
    # were watered on the same days, so the first of them is never put off on a day when the second one runs.
    groups = {}
    for zone in data["zones"]:
        groups.setdefault(tuple(zone[k] for k in ("first_due", "interval", "minutes", "flow", "covered")), []).append(zone["name"])
    for names in groups.values():
        for first, second in zip(names, names[1:]):
            for entry in output:
                ran = [r["zone"] for r in entry["runs"]]
                if (first in entry["skipped"]) != (second in entry["skipped"]):
                    return f"day {entry['day']}: {first} and {second} are alike but only one is skipped"
                if second in ran and first not in ran:
                    return f"day {entry['day']}: {second} runs instead of {first}"
                late = entry["put_off"]
                if first in late and second in late and late.index(first) > late.index(second):
                    return f"day {entry['day']}: {second} is put off before {first}"
                if first in ran and second not in ran:
                    break
    return None


# ---------------------------------------------------------------- changes

def changes(data, rng):
    made = []
    for makers in ((_drizzle,), (_soak, _soak, _extra_off_day, _rain_day_off, _dry_before),
                   (_close_earlier, _fewer_zones, _less_flow, _longer_min_run),
                   (_idle_zones, _idle_zones, _all_day_zone, _all_day_zone, _new_interval, _relabel)):
        makers = list(makers)
        rng.shuffle(makers)
        for maker in makers:
            changed = maker(data, rng)
            if changed:
                made.append((maker.__name__[1:], changed))
                break
    return made


def compare(name, data, output, changed, changed_output):
    return COMPARE[name](data, output, changed, changed_output)


def _same_before(day, output, changed_output):
    """Kind 3, used by several changes: what happens from `day` on has no effect on the days before it."""
    for old, new in zip(output[:day - 1], changed_output):
        if old != new:
            return f"day {old['day']} changed, though nothing changed before day {day}"
    return None


# Kind 3. Run time: each further millimetre since the last watering, up to and including the current day, takes
# `minutes_per_mm` from the run of a zone that isn't covered. No day becomes a rain day or stops being one.

def _drizzle(data, rng):
    rain, limit = list(data["rain"]), data["rain_limit"]
    for i, mm in enumerate(rain):
        if rng.random() < 0.35:
            low, high = (limit, 100) if mm >= limit else (0, limit - 1)
            rain[i] = max(low, min(high, mm + rng.choice((-2, -1, 1, 1, 2, 3))))
    return _copy(data, rain=rain) if rain != data["rain"] else None


def _after_drizzle(data, output, changed, changed_output):
    if _statuses(output) != _statuses(changed_output):
        return "the days without watering changed, though the rain days are the same"
    first = next(i for i, (a, b) in enumerate(zip(data["rain"], changed["rain"]), 1) if a != b)
    if reason := _same_before(first, output, changed_output):
        return reason
    if (data["minutes_per_mm"] == 0 or all(z["covered"] for z in data["zones"])) and output != changed_output:
        return "the plan changed, though rain shortens no run"
    more = [b - a for a, b in zip(data["rain"], changed["rain"])]
    old, new = _histories(output), _histories(changed_output)
    for zone in data["zones"]:
        name = zone["name"]
        before = {(day, last): (what, length) for day, what, length, last in old.get(name, ())}
        for day, what, length, last in new.get(name, ()):
            if (day, last) not in before:
                continue
            old_what, old_length = before[day, last]
            less = 0 if zone["covered"] else data["minutes_per_mm"] * sum(more[last:day])
            if what == old_what == "run" and old_length - length != less:
                return f"day {day}: {name} should run {less} minutes less than before the change of rain"
            if what == "skip" != old_what and (less <= 0 or old_length is not None and old_length - less >= data["min_run"]):
                return f"day {day}: {name} is skipped, but the change of rain doesn't make its run too short"
            if old_what == "skip" != what and (less >= 0 or length is not None and length + less >= data["min_run"]):
                return f"day {day}: {name} is not skipped, but the change of rain doesn't make its run long enough"
    return None


# Kind 3. Days without watering: a day that becomes a rain day stops watering on that day and on the next `rain_delay`
# days that are not off days. All other days keep their status.

def _soak(data, rng):
    days = [day for day, mm in enumerate(data["rain"], 1) if mm < data["rain_limit"]]
    if not days:
        return None
    changed = _copy(data)
    changed["rain"][rng.choice(days) - 1] = data["rain_limit"]
    return changed


def _after_soak(data, output, changed, changed_output):
    wet = next(i for i, (a, b) in enumerate(zip(data["rain"], changed["rain"]), 1) if a != b)
    if reason := _same_before(wet, output, changed_output):
        return reason
    left = data["rain_delay"]
    for old, new in zip(output[wet - 1:], changed_output[wet - 1:]):
        day = new["day"]
        stopped = day == wet
        if not stopped and left and day not in data["off_days"]:
            left -= 1
            stopped = True
        if stopped and new["status"] == "open":
            return f"day {day} is open, though day {wet} became a rain day"
        if not stopped and new["status"] != old["status"]:
            return f"day {day} changed its status, though the stop from day {wet} doesn't cover it"
    return None


# Kind 3. Days without watering: off days are not counted among the days of a delay, so a dry off day put in between
# leaves the status of all other days as it was.

def _extra_off_day(data, rng):
    if len(data["rain"]) >= 60:
        return None
    heavy = _heavy(data)
    after = rng.choice(heavy) if heavy and rng.random() < 0.7 else rng.randint(0, len(data["rain"]))
    changed = _copy(data, off_days=[day + (day > after) for day in data["off_days"]] + [after + 1])
    changed["rain"].insert(after, 0)
    return changed


def _after_extra_off_day(data, output, changed, changed_output):
    day = changed["off_days"][-1]
    statuses = _statuses(changed_output)
    if statuses.pop(day - 1) != "off":
        return f"day {day} was put in as an off day but isn't off"
    if statuses != _statuses(output):
        return f"an off day put in as day {day} changed the status of other days"
    return _same_before(day, output, changed_output)


# Kind 3. Days without watering: a rain day is one whether or not it is an off day. Making it an off day, or no longer
# one, changes nothing but its own status.

def _rain_day_off(data, rng):
    heavy = _heavy(data)
    if not heavy:
        return None
    day = rng.choice(heavy)
    off = data["off_days"]
    return _copy(data, off_days=[d for d in off if d != day] if day in off else [*off, day])


def _after_rain_day_off(data, output, changed, changed_output):
    (day,) = set(data["off_days"]) ^ set(changed["off_days"])
    if (changed_output[day - 1]["status"] == "off") != (day in changed["off_days"]):
        return f"day {day} has the wrong status after the change of off days"
    for old, new in zip(output, changed_output):
        if old["day"] != day and old != new:
            return f"day {old['day']} changed, though only rain day {day} became an off day or stopped being one"
    return None


# Kind 3. Days without watering: the delay of a rain day is counted from that day, so taking away all rain before it
# leaves the status of that day and all later ones, and ends every stop before it.

def _dry_before(data, rng):
    days = [day for day in _heavy(data) if any(data["rain"][:day - 1])]
    if not days:
        return None
    day = rng.choice(days)
    return _copy(data, rain=[0] * (day - 1) + data["rain"][day - 1:])


def _after_dry_before(data, output, changed, changed_output):
    day = next(i for i, mm in enumerate(changed["rain"], 1) if mm)
    if _statuses(output)[day - 1:] != _statuses(changed_output)[day - 1:]:
        return f"rain before rain day {day} changed the status of that day or a later one"
    if "rain" in _statuses(changed_output)[:day - 1]:
        return f"a day before {day} still has the status rain without any rain"
    return None


# Kind 3. Start times: a tighter limit has no effect on a day whose plan keeps to it. On the first day that doesn't, the
# runs before the first one that breaks it stay as they were.

def _tighter(output, changed_output, breaks, fate):
    """breaks(run, placed): does the run break the new limit? fate(run, entry): why its new entry can't be, or None."""
    for old, new in zip(output, changed_output):
        runs = old["runs"]
        first = next((i for i, run in enumerate(runs) if breaks(run, runs[:i])), None)
        if first is None:
            if old != new:
                return f"day {old['day']} changed, though its plan keeps to the tighter limit"
            continue
        if new["runs"][:first] != runs[:first] or new["skipped"] != old["skipped"]:
            return f"day {old['day']}: the turns that keep to the tighter limit changed"
        return fate(runs[first], new)
    return None


# Kind 3. Start times: a zone whose run would end after `close` is put off; a run may end exactly at `close`.

def _close_earlier(data, rng):
    window = data["close"] - data["open"]
    if window < 2:
        return None
    guesses = [z["minutes"] * data["percent"] // 100 for z in data["zones"]]
    guesses = [g for g in guesses + [a + b for a, b in zip(guesses, guesses[1:])] if 1 <= g < window]
    length = rng.choice(guesses) if guesses and rng.random() < 0.7 else rng.randint((window + 1) // 2, window - 1)
    return _copy(data, close=data["open"] + length)


def _after_close_earlier(data, output, changed, changed_output):
    return _tighter(
        output, changed_output, lambda run, placed: run["end"] > changed["close"],
        lambda run, new: None if run["zone"] in new["put_off"] else f"{run['zone']} would end after close but isn't put off")


def _starts_later(run, new):
    if run["zone"] in new["put_off"] or any(r["zone"] == run["zone"] and r["start"] > run["start"] for r in new["runs"]):
        return None
    return f"day {new['day']}: {run['zone']} has to wait now, but neither starts later nor is put off"


# Kind 3. Start times: at most `max_zones` zones at once, the new one included.

def _fewer_zones(data, rng):
    most = min(data["max_zones"], len(data["zones"]) + 1) - 1
    return _copy(data, max_zones=rng.randint(1, most)) if most else None


def _after_fewer_zones(data, output, changed, changed_output):
    def breaks(run, placed):
        return 1 + sum(p["end"] > run["start"] for p in placed) > changed["max_zones"]
    return _tighter(output, changed_output, breaks, _starts_later)


# Kind 3. Start times: at most `max_flow` together, the new zone included.

def _less_flow(data, rng):
    flows = [z["flow"] for z in data["zones"]]
    low, high = max(flows), data["max_flow"] - 1
    if low > high:
        return None
    sums = [a + b for i, a in enumerate(flows) for b in flows[:i] if low <= a + b <= high]
    return _copy(data, max_flow=rng.choice(sums) if sums and rng.random() < 0.8 else rng.choice((low, high)))


def _after_less_flow(data, output, changed, changed_output):
    flow = {z["name"]: z["flow"] for z in data["zones"]}

    def breaks(run, placed):
        return sum(flow[p["zone"]] for p in [*placed, run] if p["end"] > run["start"]) > changed["max_flow"]
    return _tighter(output, changed_output, breaks, _starts_later)


# Kind 3. Run time: a zone is skipped if its run is less than `min_run`. A higher `min_run` turns runs that are now too
# short into skips and has no effect on a day without any.

def _longer_min_run(data, rng):
    return _copy(data, min_run=min(60, data["min_run"] + rng.choice((1, 1, 2, 4)))) if data["min_run"] < 60 else None


def _after_longer_min_run(data, output, changed, changed_output):
    least = changed["min_run"]
    for old, new in zip(output, changed_output):
        day = old["day"]
        short = [r["zone"] for r in old["runs"] if r["end"] - r["start"] < least]
        if not set(short) | set(old["skipped"]) <= set(new["skipped"]):
            return f"day {day}: a run shorter than the higher min_run is not skipped"
        if not set(new["skipped"]) <= {*short, *old["skipped"], *old["put_off"]}:
            return f"day {day}: a run that is still long enough is skipped"
        if short:
            return None
        if new["runs"] != old["runs"] or new["status"] != old["status"]:
            return f"day {day}: the runs changed, though all are still long enough"
        if new["put_off"] != [name for name in old["put_off"] if name not in new["skipped"]]:
            return f"day {day}: the zones put off changed in more than being skipped"
        if new["skipped"] != old["skipped"]:
            return None
    return None


# Kind 3. Items added that have no effect on the other zones. Order and start times: a zone too long for the opening time
# is put off on every open day from `first_due` on and doesn't affect the zones after it. Run time: a zone too short for
# `min_run` is skipped. Due zones: it is skipped on the first open day from `first_due` on, and then not before `interval`
# days have passed, but on the first open day after that.

def _new_names(data, rng, count):
    used, names = {z["name"] for z in data["zones"]}, []
    while len(names) < count:
        name = "".join(rng.choice(ascii_lowercase) for _ in range(rng.randint(3, 6)))
        if name not in used:
            used.add(name)
            names.append(name)
    return names


def _idle_zones(data, rng):
    days, room = len(data["rain"]), 20 - len(data["zones"])
    dues = [z["first_due"] for z in data["zones"]]
    added = []
    least = max(100 * (data["close"] - data["open"]) // data["percent"] + 1, -(-100 * data["min_run"] // data["percent"]))
    if least <= 600:
        for _ in range(2):
            added.append({"first_due": rng.choice((rng.choice(dues), rng.randint(1, days))), "interval": rng.randint(1, 5),
                          "minutes": rng.randint(least, min(600, least + 20)), "covered": True,
                          "flow": rng.choice((data["max_flow"], rng.randint(1, data["max_flow"])))})
    if data["percent"] <= 100 * (data["min_run"] - 1):
        added.append({"first_due": rng.randint(1, max(1, days // 2)), "interval": rng.choice((1, 2, 3, rng.randint(1, days))),
                      "minutes": 1, "flow": rng.randint(1, data["max_flow"]), "covered": rng.random() < 0.5})
    added = added[-room:] if room else []
    if not added:
        return None
    changed = _copy(data)
    for name, zone in zip(_new_names(data, rng, len(added)), added):
        changed["zones"].insert(rng.randint(0, len(changed["zones"])), {"name": name, **zone})
    return changed


def _after_idle_zones(data, output, changed, changed_output):
    known = {z["name"] for z in data["zones"]}
    added = [z for z in changed["zones"] if z["name"] not in known]
    # Kind 3 (no effect). Neither zone ever runs, so without them the plan is as it was.
    for old, new in zip(output, changed_output):
        rest = {**new, "runs": [r for r in new["runs"] if r["zone"] in known],
                "skipped": [n for n in new["skipped"] if n in known], "put_off": [n for n in new["put_off"] if n in known]}
        if rest != old:
            return f"day {old['day']}: zones that never run changed the plan of the others"
    turns = _histories(changed_output)
    open_days = [entry["day"] for entry in changed_output if entry["status"] == "open"]
    for zone in added:
        name, what = zone["name"], "skip" if zone["minutes"] == 1 and _too_short(changed) else "put"
        found = turns.get(name, [])
        if any(turn[1] != what for turn in found):
            return f"{name} should only ever be {'skipped' if what == 'skip' else 'put off'}"
        days = [turn[0] for turn in found]
        from_first = [day for day in open_days if day >= zone["first_due"]]
        # Kind 3 (stated effect). Start times: a zone whose run would end after `close` is put off; it stays due.
        if what == "put":
            if days != from_first:
                return f"{name} can never run but isn't put off on every open day from {zone['first_due']} on"
            continue
        # Kind 3 (stated effect). Due zones: due on `first_due`, stays due until an open day, next due `interval` days later.
        if days[:1] != from_first[:1]:
            return f"{name} isn't skipped on the first open day from {zone['first_due']} on"
        for day, following in zip(days, [*days[1:], None]):
            if following != next((d for d in open_days if d >= day + zone["interval"]), None):
                return f"{name} was skipped on day {day} and isn't due again {zone['interval']} days later"
    return None


def _too_short(data):
    return data["percent"] <= 100 * (data["min_run"] - 1)


# Kind 3. An item added whose effect is known. Start times: a zone that runs from `open` to `close`, together with one more
# place and the water it draws, leaves the others the same room. It is the first in order on the first open day.

def _all_day_zone(data, rng):
    window = data["close"] - data["open"]
    minutes, rest = divmod(100 * window, data["percent"])
    if (rest or minutes > 600 or window < data["min_run"] or len(data["zones"]) >= 20 or data["max_zones"] >= 20
            or data["max_flow"] >= 1000):
        return None
    flow = rng.randint(1, min(30, 1000 - data["max_flow"]))
    changed = _copy(data, max_zones=data["max_zones"] + 1, max_flow=data["max_flow"] + flow)
    changed["zones"].insert(0, {"name": _new_names(data, rng, 1)[0], "first_due": 1, "interval": 60, "minutes": minutes,
                                "flow": flow, "covered": True})
    return changed


def _after_all_day_zone(data, output, changed, changed_output):
    if _statuses(output) != _statuses(changed_output):
        return "a zone added changed the status of a day"
    name = changed["zones"][0]["name"]
    for old, new in zip(output, changed_output):
        if old["status"] == "open":
            whole = {"zone": name, "start": data["open"], "end": data["close"]}
            if new != {**old, "runs": [whole, *old["runs"]]}:
                return f"day {old['day']}: a zone that runs all day in a place of its own changed the other runs"
            return None
    return None


# Kind 3. Due zones: `interval` matters only once the zone has been watered. After its first watering it is next due the new
# number of days later, and stays due until an open day.

def _new_interval(data, rng):
    zones = [i for i, z in enumerate(data["zones"]) if z["first_due"] < len(data["rain"])]
    if not zones:
        return None
    changed = _copy(data)
    zone = changed["zones"][rng.choice(zones)]
    zone["interval"] = rng.choice([n for n in (1, 2, 3, 4, 6) if n != zone["interval"]])
    return changed


def _after_new_interval(data, output, changed, changed_output):
    zone = next(b for a, b in zip(data["zones"], changed["zones"]) if a != b)
    name = zone["name"]
    watered = next((turn[0] for turn in _histories(output).get(name, ()) if turn[1] != "put"), None)
    if reason := _same_before(watered + 1 if watered else len(output) + 1, output, changed_output):
        return reason
    if watered:
        due = next((entry["day"] for entry in changed_output[watered:]
                    if entry["status"] == "open" and entry["day"] >= watered + zone["interval"]), None)
        turn = next((turn[0] for turn in _histories(changed_output)[name] if turn[0] > watered), None)
        if turn != due:
            return f"{name}, watered on day {watered}, isn't due again {zone['interval']} days later"
    return None


# Kind 3 (shift, scale, new order). Names, the order of `off_days` and the unit of water have no effect; a later opening
# time shifts every start and end.

def _relabel(data, rng):
    zones = data["zones"]
    order = sorted(range(len(zones)), key=lambda i: zones[i]["name"], reverse=True)
    names = dict(zip(order, sorted(_new_names(data, rng, len(zones)))))
    scale = rng.randint(1, max(1, min(5, 1000 // data["max_flow"])))
    opens = rng.randint(0, 1440 - (data["close"] - data["open"]))
    off_days = list(data["off_days"])
    rng.shuffle(off_days)
    return _copy(data, off_days=off_days, open=opens, close=opens + data["close"] - data["open"],
                 max_flow=data["max_flow"] * scale,
                 zones=[{**z, "name": names[i], "flow": z["flow"] * scale} for i, z in enumerate(zones)])


def _after_relabel(data, output, changed, changed_output):
    names = {a["name"]: b["name"] for a, b in zip(data["zones"], changed["zones"])}
    shift = changed["open"] - data["open"]
    for old, new in zip(output, changed_output):
        moved = {**old, "skipped": [names[n] for n in old["skipped"]], "put_off": [names[n] for n in old["put_off"]],
                 "runs": [{"zone": names[r["zone"]], "start": r["start"] + shift, "end": r["end"] + shift} for r in old["runs"]]}
        if moved != new:
            return f"day {old['day']}: other names, units or opening times changed more than those"
    return None


COMPARE = {
    "drizzle": _after_drizzle, "soak": _after_soak, "extra_off_day": _after_extra_off_day,
    "rain_day_off": _after_rain_day_off, "dry_before": _after_dry_before, "close_earlier": _after_close_earlier,
    "fewer_zones": _after_fewer_zones, "less_flow": _after_less_flow, "longer_min_run": _after_longer_min_run,
    "idle_zones": _after_idle_zones, "all_day_zone": _after_all_day_zone, "new_interval": _after_new_interval,
    "relabel": _after_relabel,
}
