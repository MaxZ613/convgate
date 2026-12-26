"""Properties of a right irrigation plan. The kinds 1, 2 and 3 are those of the brief."""
import copy

DAY = {"day", "status", "runs", "skipped", "put_off"}
LISTS = ("runs", "skipped", "put_off")


# ---- one output ----

def check(data, output):
    # Kind 1, "Output": one entry per day, exactly the keys shown, integers, known names.
    return _shape(data, output) or _days(data, output) or _runs(data, output) or _history(data, output)


def _shape(data, output):
    names = {zone["name"] for zone in data["zones"]}
    if type(output) is not list or len(output) != len(data["rain"]):
        return "not a list with one entry per day"
    for number, entry in enumerate(output, start=1):
        where = f"day {number}"
        if type(entry) is not dict or set(entry) != DAY:
            return f"{where}: not an object with the right keys"
        if type(entry["day"]) is not int or entry["day"] != number:
            return f"{where}: wrong day number"
        if type(entry["status"]) is not str or entry["status"] not in ("open", "off", "rain"):
            return f"{where}: unknown status"
        if any(type(entry[key]) is not list for key in LISTS):
            return f"{where}: runs, skipped and put_off must be lists"
        for run in entry["runs"]:
            if type(run) is not dict or set(run) != {"zone", "start", "end"}:
                return f"{where}: a run without the right keys"
            if type(run["start"]) is not int or type(run["end"]) is not int:
                return f"{where}: a time that is not an integer"
        listed = [run["zone"] for run in entry["runs"]] + entry["skipped"] + entry["put_off"]
        if any(type(name) is not str or name not in names for name in listed):
            return f"{where}: an unknown zone"
        # Kind 1, "Order and start times": a zone runs once, is skipped or is put off.
        if len(set(listed)) != len(listed):
            return f"{where}: a zone is listed twice"
        # Kind 1, "Output": the lists are empty on days that are not open.
        if listed and entry["status"] != "open":
            return f"{where}: not open, but zones are listed"
    return None


def _days(data, output):
    stormy = False
    for entry, rain in zip(output, data["rain"]):
        day, status, storm = entry["day"], entry["status"], rain >= data["rain_limit"]
        stormy = stormy or storm
        # Kind 1, "Days without watering": nothing is watered on an off day; "Output": only off days are called off.
        if status == "open" and day in data["off_days"]:
            return f"day {day}: an off day is open"
        if status == "off" and day not in data["off_days"]:
            return f"day {day}: off, but not an off day"
        # Kind 1, "Days without watering": nothing is watered on a day with rain_limit or more.
        if status == "open" and storm:
            return f"day {day}: open in spite of its rain"
        # Kind 1, "Days without watering": a rain stop needs a rain day, that day or before.
        if status == "rain" and not stormy:
            return f"day {day}: a rain stop without a rain day"
    return None


def _runs(data, output):
    zones = {zone["name"]: zone for zone in data["zones"]}
    places = {zone["name"]: i for i, zone in enumerate(data["zones"])}
    fallen = 0
    for entry, rain in zip(output, data["rain"]):
        where = f"day {entry['day']}"
        fallen += rain
        placed = []
        for run in entry["runs"]:
            zone, start, end = zones[run["zone"]], run["start"], run["end"]
            length = end - start
            # Kind 1, "Order and start times": between open and close.
            if start < data["open"] or end > data["close"]:
                return f"{where}: {zone['name']} runs outside the opening time"
            # Kind 1, "Run time": no run is shorter than min_run.
            if length < data["min_run"]:
                return f"{where}: {zone['name']} runs for less than min_run"
            # Kind 1, "Run time": rounded up and shortened by no more than all the rain so far (a bound from below only).
            loss = 0 if zone["covered"] else data["minutes_per_mm"] * fallen
            if 100 * (length + loss) < zone["minutes"] * data["percent"]:
                return f"{where}: {zone['name']} runs too short"
            # Kind 1, "Run time": a setting up to 100 never lengthens a run, and one up to 200 at most doubles it.
            if length > zone["minutes"] * (1 if data["percent"] <= 100 else 2):
                return f"{where}: {zone['name']} runs too long"
            last = placed[-1][0] if placed else data["open"]
            # Kind 1, "Order and start times": not before the start of a zone already placed.
            if start < last:
                return f"{where}: {zone['name']} starts before a zone placed earlier"
            # Kind 1, "Order and start times": room only appears when a run ends, so other start times don't occur.
            if start != last and all(start != other[1] for other in placed):
                return f"{where}: {zone['name']} starts at a minute at which nothing changes"
            # Kind 1, "Order and start times": max_zones and max_flow hold when a run starts.
            if not _room(data, placed, start, zone["flow"]):
                return f"{where}: too many zones or too much water when {zone['name']} starts"
            # Kind 1, "Order and start times": a zone only waits if there was no room at the start of the zone before it.
            if start > last and _room(data, placed, last, zone["flow"]):
                return f"{where}: {zone['name']} waits although there is room"
            placed.append((start, end, zone["flow"]))
        # Kind 1, "Order and start times": a zone is only put off if its longest possible run doesn't fit after all the others.
        free = data["close"] - max([data["open"], *(run[1] for run in placed)])
        for name in entry["put_off"]:
            if zones[name]["minutes"] * data["percent"] <= 100 * free:
                return f"{where}: {name} is put off but would fit after the last run"
        # Kind 1, "Output": skipped is in the order of zones.
        if [places[name] for name in entry["skipped"]] != sorted(places[name] for name in entry["skipped"]):
            return f"{where}: skipped is not in the order of zones"
    return None


def _room(data, placed, minute, flow):
    running = [run[2] for run in placed if run[1] > minute]
    return len(running) < data["max_zones"] and sum(running) + flow <= data["max_flow"]


def _history(data, output):
    zones = {zone["name"]: zone for zone in data["zones"]}
    places = {zone["name"]: i for i, zone in enumerate(data["zones"])}
    watered, waiting, before = {}, [], 0  # the last watering, the zones put off on the last open day, that day
    for entry in output:
        if entry["status"] != "open":
            continue
        day = entry["day"]
        lengths = {run["zone"]: run["end"] - run["start"] for run in entry["runs"]}
        listed = [*lengths, *entry["skipped"], *entry["put_off"]]
        for name in listed:
            # Kind 1, "Due zones": not before first_due, and waterings at least `interval` days apart.
            if day < zones[name]["first_due"]:
                return f"day {day}: {name} is not due yet"
            if name in watered and day - watered[name] < zones[name]["interval"]:
                return f"day {day}: {name} was watered less than its interval ago"
        # Kind 1, "Due zones": a zone that was put off stays due.
        for name in waiting:
            if name not in listed:
                return f"day {day}: {name} was put off and is now missing"
        for order in (list(lengths), entry["put_off"]):
            for i, second in enumerate(order):
                for first in order[:i]:
                    # Kind 1, order rule 1: a zone put off earlier has been due longer than one watered on that day or since.
                    if second in waiting and watered.get(first, 0) >= before:
                        return f"day {day}: {first} comes before {second}, which was put off"
                    a, b = zones[first], zones[second]
                    new = first not in watered and second not in watered
                    # Kind 1, order rule 1: of two zones never watered, the one with the earlier first_due first.
                    if new and a["first_due"] > b["first_due"]:
                        return f"day {day}: {first} comes before {second}, which was due earlier"
                    same = (new and a["first_due"] == b["first_due"]) or (
                        first in watered and watered[first] == watered.get(second) and a["interval"] == b["interval"])
                    if same and first in lengths:
                        # Kind 1, order rule 2: due since the same day, so the longer run first.
                        if lengths[first] < lengths[second]:
                            return f"day {day}: {first} comes before {second}, which runs longer"
                        # Kind 1, order rule 3: equal runs in the order of zones.
                        if lengths[first] == lengths[second] and places[first] > places[second]:
                            return f"day {day}: {first} and {second} are not in the order of zones"
        for name in [*lengths, *entry["skipped"]]:
            watered[name] = day
        waiting, before = entry["put_off"], day
    return None


# ---- changed inputs ----

def changes(data, rng):
    makers = {"storm": 3, "extra zones": 3, "rain": 3, "min_run": 2, "close": 2, "off day": 1.5, "reorder": 1.5, "disguise": 1.5}
    order = sorted(makers, key=lambda name: rng.random() ** (1 / makers[name]), reverse=True)
    made = []
    for name in order:
        changed = copy.deepcopy(data)
        if len(made) < 4 and MAKERS[name](changed, rng):
            made.append((name, changed))
    return made


def _storm(data, rng):
    limit, rain = data["rain_limit"], data["rain"]
    dry = [i for i, amount in enumerate(rain) if amount < limit]
    if not dry:
        return False
    storms = [i for i, amount in enumerate(rain) if amount >= limit]
    near = [i for i in dry if any(-2 <= i - j <= 2 for j in storms)]
    off = [i for i in dry if i + 1 in data["off_days"]]
    before_off = [i for i in dry if i + 2 in data["off_days"]]
    day = rng.choice(rng.choice([group for group in (near, near, off, before_off, dry) if group]))
    rain[day] = limit if rng.random() < 0.7 else rng.randint(limit, 100)
    return True


def _extra_zones(data, rng):
    zones, days, percent = data["zones"], len(data["rain"]), data["percent"]
    names = {zone["name"] for zone in zones}
    window = data["close"] - data["open"]
    long = max(2, max(window, data["min_run"]) * 100 // percent + 1)
    if rng.random() < 0.3:
        long = max(long, 600)
    extras = []
    if long <= 600:
        extras.append((rng.randint(1, min(days, 8)), rng.randint(1, 5), long))
    if percent <= 100 * (data["min_run"] - 1):
        extras.append((rng.randint(1, min(days, 8)), rng.choice((1, 60)), 1))
    if days < 60:
        extras.append((rng.randint(days + 1, 60), 1, rng.randint(1, 60)))
    extras = extras[:20 - len(zones)]
    for first_due, interval, minutes in extras:
        name = _name(rng, names)
        names.add(name)
        zones.insert(rng.randint(0, len(zones)), {
            "name": name, "first_due": first_due, "interval": interval, "minutes": minutes,
            "flow": rng.choice((data["max_flow"], rng.randint(1, data["max_flow"]))), "covered": True})
    return bool(extras)


def _name(rng, taken):
    while True:
        name = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(3, 6)))
        if name not in taken:
            return name


def _rain(data, rng):
    limit, rain = data["rain_limit"], data["rain"]
    day = rng.randrange(len(rain))
    low, high = (0, limit - 1) if rain[day] < limit else (limit, 100)
    choices = [amount for amount in range(max(low, rain[day] - 4), min(high, rain[day] + 4) + 1) if amount != rain[day]]
    if not choices:
        return False
    rain[day] = rng.choice(choices)
    return True


def _min_run(data, rng):
    zone = rng.choice(data["zones"])
    time = -(-zone["minutes"] * data["percent"] // 100)
    if not zone["covered"]:
        time -= data["minutes_per_mm"] * rng.choice((0, 0, 1, 2, 3, sum(data["rain"][:zone["first_due"]])))
    new = max(1, min(60, time))
    if new == data["min_run"]:
        new = new - 1 if new > 1 else 2
    data["min_run"] = new
    return True


def _close(data, rng):
    if data["close"] == 1440:
        return False
    data["close"] = min(1440, data["close"] + rng.choice((1, rng.randint(1, 10), rng.randint(10, 60), 1440)))
    return True


def _off_day(data, rng):
    free = [day for day in range(1, len(data["rain"]) + 1) if day not in data["off_days"]]
    if not free:
        return False
    storms = [i + 1 for i, amount in enumerate(data["rain"]) if amount >= data["rain_limit"]]
    groups = [[day for day in free if day in storms], [day for day in free if day - 1 in storms or day - 2 in storms], free]
    data["off_days"].append(rng.choice(rng.choice([group for group in groups if group])))
    return True


def _reorder(data, rng):
    if len(data["zones"]) < 2:
        return False
    if rng.random() < 0.5:
        data["zones"].reverse()
    else:
        rng.shuffle(data["zones"])
    return True


def _disguise(data, rng):
    zones = data["zones"]
    names = set()
    while len(names) < len(zones):
        names.add(_name(rng, names))
    by_name = sorted(zones, key=lambda zone: zone["name"], reverse=True)
    for zone, name in zip(by_name, sorted(names)):
        zone["name"] = name
    shift = rng.randint(-data["open"], 1440 - data["close"])
    data["open"] += shift
    data["close"] += shift
    factor = rng.randint(1, min(7, 1000 // data["max_flow"]))
    data["max_flow"] *= factor
    for zone in zones:
        zone["flow"] *= factor
    shares = [zone["minutes"] * data["percent"] for zone in zones]
    settings = [q for q in range(1, 201) if q != data["percent"] and all(s % q == 0 and s // q <= 600 for s in shares)]
    if settings:
        data["percent"] = 100 if 100 in settings else rng.choice(settings)
        for zone, share in zip(zones, shares):
            zone["minutes"] = share // data["percent"]
    if data["max_zones"] >= len(zones):
        data["max_zones"] = rng.randint(len(zones), 20)
    rng.shuffle(data["off_days"])
    return True


MAKERS = {"storm": _storm, "extra zones": _extra_zones, "rain": _rain, "min_run": _min_run, "close": _close,
          "off day": _off_day, "reorder": _reorder, "disguise": _disguise}


# ---- two outputs ----

def compare(name, data, output, changed, changed_output):
    return COMPARERS[name](data, output, changed, changed_output)


def _first(one, two):
    return next((i for i, pair in enumerate(zip(one, two)) if pair[0] != pair[1]), None)


def _compare_storm(data, output, changed, changed_output):
    # Kind 3, "Days without watering": one more rain day stops the watering on that day and on the next rain_delay days that
    # are not off days. All other days keep their status, since every rain day's delay is counted from its own day.
    at = _first(data["rain"], changed["rain"])
    if output[:at] != changed_output[:at]:
        return "a later rain day changes earlier days"
    left = data["rain_delay"] + 1
    for old, new in zip(output[at:], changed_output[at:]):
        off = old["day"] in data["off_days"]
        status = "rain" if left and not off else old["status"]
        left -= 1 if left and (not off or old["day"] == at + 1) else 0
        if new["status"] != status:
            return f"day {old['day']}: {new['status']} after a rain day was added on day {at + 1}"
    return None


def _compare_off_day(data, output, changed, changed_output):
    # Kind 3, "Days without watering": a new off day is off. Within a delay it isn't counted, so the delay takes the next open
    # day instead, unless another rain day comes first. On a rain day it changes nothing else.
    at = next(day for day in changed["off_days"] if day not in data["off_days"])
    old_status = output[at - 1]["status"]
    if output[:at - 1] != changed_output[:at - 1]:
        return "a later off day changes earlier days"
    if changed_output[at - 1]["status"] != "off":
        return f"day {at}: the new off day is not off"
    storms = [day for day, rain in enumerate(data["rain"], start=1) if rain >= data["rain_limit"]]
    if at in storms:
        return None if output[at:] == changed_output[at:] else f"an off day on the rain day {at} changes later days"
    moved = None
    if old_status == "rain":
        moved = next((entry["day"] for entry in output[at:] if entry["status"] == "open"), None)
        if moved and any(at < day < moved for day in storms):
            moved = None
    for old, new in zip(output[at:], changed_output[at:]):
        if new["status"] != ("rain" if old["day"] == moved else old["status"]):
            return f"day {old['day']}: {new['status']} after day {at} became an off day"
    return None


def _compare_extra_zones(data, output, changed, changed_output):
    # Kind 3, "Order and start times", "Due zones" and "Run time": a zone too long for the opening time is put off on every
    # open day from first_due on. One too short is skipped, which counts as watering: with interval 1 on every open day from
    # first_due on, with interval 60 once. One due after the period is never listed. None of them affects the other zones.
    known = {zone["name"] for zone in data["zones"]}
    extras = [zone for zone in changed["zones"] if zone["name"] not in known]
    for old, new in zip(output, changed_output):
        rest = {**new, "runs": [run for run in new["runs"] if run["zone"] in known],
                "skipped": [name for name in new["skipped"] if name in known],
                "put_off": [name for name in new["put_off"] if name in known]}
        if rest != old:
            return f"day {old['day']}: zones that never run change the plan of the others"
    for zone in extras:
        days = [entry["day"] for entry in output if entry["status"] == "open" and entry["day"] >= zone["first_due"]]
        key = "skipped" if zone["minutes"] == 1 else "put_off"
        if key == "skipped" and zone["interval"] == 60:
            days = days[:1]
        found = [entry["day"] for entry in changed_output if zone["name"] in entry[key]]
        listed = [entry["day"] for entry in changed_output if zone["name"] in _kinds(entry)]
        if found != days or listed != days:
            return f"the added zone {zone['name']} is not {key} on the right days"
    return None


def _kinds(entry):
    """{zone: (list it is in, its run time or None)}"""
    kinds = {run["zone"]: ("runs", run["end"] - run["start"]) for run in entry["runs"]}
    kinds.update({name: ("skipped", None) for name in entry["skipped"]})
    kinds.update({name: ("put_off", None) for name in entry["put_off"]})
    return kinds


def _follow(data, output, changed, changed_output, each_day, day_of_rain=None, cut=0):
    """Compares day by day for as long as the same zones were watered. From day_of_rain on, the runs of zones that aren't
    covered are `cut` minutes shorter, until they are watered."""
    old_min, new_min = data["min_run"], changed["min_run"]
    wet = set()
    for old, new in zip(output, changed_output):
        day = old["day"]
        if day == day_of_rain:
            wet = {zone["name"] for zone in data["zones"] if not zone["covered"]}
        # Kind 3, "Days without watering": none of these changes moves a stop.
        if old["status"] != new["status"]:
            return f"day {day}: another status"
        before, after = _kinds(old), _kinds(new)
        # Kind 3, "Due zones": the same waterings so far, so the same zones are due.
        if before.keys() != after.keys():
            return f"day {day}: other zones are due"
        for name, (was, long) in before.items():
            now, length = after[name]
            less = cut if name in wet else 0
            # Kind 3, "Run time": a millimetre since the last watering takes minutes_per_mm; nothing else changes a run time.
            if long is not None and length is not None and length != long - less:
                return f"day {day}: {name} runs {length} minutes after {long}, with {less} fewer expected"
            # Kind 3, "Run time": the changed run time is skipped if it is less than min_run, and not otherwise.
            if long is not None and (now == "skipped") != (long - less < new_min):
                return f"day {day}: {name} is {now} at a run time of {long - less}"
            if length is not None and (was == "skipped") != (length + less < old_min):
                return f"day {day}: {name} was {was} at a run time of {length + less}"
            if was == "skipped" != now and less >= 0 and new_min >= old_min:
                return f"day {day}: {name} is no longer skipped"
            if now == "skipped" != was and less <= 0 and new_min <= old_min:
                return f"day {day}: {name} is now skipped"
        reason = each_day(old, new, wet)
        if reason:
            return f"day {day}: {reason}"
        done = {name for name, (kind, _) in before.items() if kind != "put_off"}
        if done != {name for name, (kind, _) in after.items() if kind != "put_off"}:
            return None
        wet -= done
    return None


def _same_if_untouched(old, new, wet):
    # Kind 3, "Order and start times": with the same run times and the same zones skipped, the day is the same.
    if old["skipped"] == new["skipped"] and not wet & _kinds(old).keys() and old != new:
        return "another plan for the same run times"
    return None


def _compare_rain(data, output, changed, changed_output):
    # Kind 3, "Run time": see _follow.
    at = _first(data["rain"], changed["rain"])
    cut = data["minutes_per_mm"] * (changed["rain"][at] - data["rain"][at])
    return _follow(data, output, changed, changed_output, _same_if_untouched, at + 1, cut)


def _compare_min_run(data, output, changed, changed_output):
    # Kind 3, "Run time": see _follow.
    return _follow(data, output, changed, changed_output, _same_if_untouched)


def _compare_close(data, output, changed, changed_output):
    def each_day(old, new, wet):
        # Kind 3, "Order and start times": closing later only lets zones run that were put off, and the first of them on a
        # day has the same runs before it, so it ends after the old closing time.
        if old["runs"] == new["runs"]:
            return None if old == new else "another plan with the same runs"
        at = next((i for i, run in enumerate(new["runs"]) if old["runs"][i:i + 1] != [run]), None)
        if at is None:
            return "fewer runs although it closes later"
        run = new["runs"][at]
        if run["zone"] not in old["put_off"] or run["end"] <= data["close"]:
            return f"the later closing time changes the run of {run['zone']}"
        return None

    return _follow(data, output, changed, changed_output, each_day)


def _compare_reorder(data, output, changed, changed_output):
    def each_day(old, new, wet):
        # Kind 3, order rules 1 to 3: the order of zones only decides between equal run times.
        if old["runs"] == new["runs"]:
            return None
        pairs = list(zip(old["runs"], new["runs"]))
        at = next((i for i, (one, two) in enumerate(pairs) if one != two), None)
        if at is None:
            return "another number of runs in another order of zones"
        one, two = pairs[at]
        if one["zone"] == two["zone"] or one["end"] - one["start"] != two["end"] - two["start"]:
            return f"the order of zones decides between {one['zone']} and {two['zone']}"
        return None

    return _follow(data, output, changed, changed_output, each_day)


def _compare_disguise(data, output, changed, changed_output):
    # Kind 3, "Input", "Run time" and "Order and start times": new names, open and close shifted together, all flows scaled
    # together, the same percent of the minutes written differently, more or fewer places than are needed at once.
    # Only names and times change.
    names = {old["name"]: new["name"] for old, new in zip(data["zones"], changed["zones"])}
    shift = changed["open"] - data["open"]
    for old, new in zip(output, changed_output):
        expected = {**old, "runs": [{"zone": names[run["zone"]], "start": run["start"] + shift, "end": run["end"] + shift}
                                    for run in old["runs"]],
                    "skipped": [names[name] for name in old["skipped"]], "put_off": [names[name] for name in old["put_off"]]}
        if new != expected:
            return f"day {old['day']}: another plan for the same garden"
    return None


COMPARERS = {"storm": _compare_storm, "extra zones": _compare_extra_zones, "rain": _compare_rain,
             "min_run": _compare_min_run, "close": _compare_close, "off day": _compare_off_day,
             "reorder": _compare_reorder, "disguise": _compare_disguise}
