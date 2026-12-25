"""What must hold for any right answer to irrigation_plan, without knowing the answer."""

KEYS = {"day", "status", "runs", "skipped", "put_off"}


def check(data, output):
    # Kind 1 (shape): one entry per day in order, with the keys and types of the spec.
    if type(output) is not list or len(output) != len(data["rain"]):
        return "not one entry per day"
    zones = {zone["name"]: zone for zone in data["zones"]}
    place = {name: i for i, name in enumerate(zones)}
    due = {name: zone["first_due"] for name, zone in zones.items()}  # by what the output itself says was watered
    for day, row in enumerate(output, 1):
        if type(row) is not dict or row.keys() != KEYS or type(row["day"]) is not int or row["day"] != day:
            return f"day {day}: wrong keys or day number"
        runs, skipped, put_off = row["runs"], row["skipped"], row["put_off"]
        if row["status"] not in ("open", "off", "rain") or not all(type(part) is list for part in (runs, skipped, put_off)):
            return f"day {day}: wrong status or lists"
        for run in runs:
            if (type(run) is not dict or run.keys() != {"zone", "start", "end"}
                    or type(run["start"]) is not int or type(run["end"]) is not int):
                return f"day {day}: a run with the wrong keys or types"
        # Kind 1 (names, no repeats): a zone runs, is skipped or is put off, one of the three at most.
        ran = [run["zone"] for run in runs]
        named = ran + skipped + put_off
        if not all(type(name) is str and name in zones for name in named) or len(set(named)) != len(named):
            return f"day {day}: an unknown zone, or one that is listed twice"
        # Kind 1: nothing is watered on off days and rain days, and the lists of a day that is not open are empty.
        wet = data["rain"][day - 1] >= data["rain_limit"]
        if row["status"] != "open" and named or row["status"] == "open" and (wet or day in data["off_days"]):
            return f"day {day}: watered on a day without watering"
        if row["status"] == "off" and day not in data["off_days"]:
            return f"day {day}: off, but not an off day"
        # Kind 1 (bound): a stop for rain reaches at most `rain_delay` days that are not off days after some rain day.
        if row["status"] == "rain" and not wet:
            last = max([d for d in range(1, day) if data["rain"][d - 1] >= data["rain_limit"]], default=None)
            if last is None or sum(d not in data["off_days"] for d in range(last + 1, day + 1)) > data["rain_delay"]:
                return f"day {day}: stopped for rain, but no rain day is near enough"
        # Kind 1 (order): skipped zones are in the order of `zones`.
        if [place[name] for name in skipped] != sorted(place[name] for name in skipped):
            return f"day {day}: skipped zones out of order"
        # Kind 1 (bound): waterings, skipped ones too, are at least `interval` days apart, the first not before `first_due`.
        for name in named:
            if due[name] > day:
                return f"day {day}: {name} is not due yet"
        # Kind 1 (order): longest due first, then the longer run, then the order of `zones`.
        turns = [(due[run["zone"]], run["start"] - run["end"], place[run["zone"]]) for run in runs]
        if turns != sorted(turns) or [due[name] for name in put_off] != sorted(due[name] for name in put_off):
            return f"day {day}: zones out of order"
        reason = _runs_problem(data, zones, runs)
        if reason:
            return f"day {day}: {reason}"
        for name in ran + skipped:
            due[name] = day + zones[name]["interval"]
    return None


def _runs_problem(data, zones, runs):
    earliest = data["open"]
    for n, run in enumerate(runs):
        zone, length = zones[run["zone"]], run["end"] - run["start"]
        # Kind 1 (bounds): between `open` and `close`, not before a zone placed earlier, and not shorter than `min_run`.
        if run["start"] < earliest or run["end"] > data["close"] or length < data["min_run"]:
            return f"the run of {run['zone']} is too early, too late or too short"
        # Kind 1 (bounds): the seasonal share is rounded up, so a covered zone never runs for less than that; rain only makes
        # the run of another zone shorter.
        if zone["covered"] and 100 * length < zone["minutes"] * data["percent"]:
            return f"the run of {run['zone']} is shorter than its share of the minutes"
        if not zone["covered"] and 100 * (length - 1) >= zone["minutes"] * data["percent"]:
            return f"the run of {run['zone']} is longer than its share of the minutes"
        # Kind 1 (bounds): `max_zones` and `max_flow` at the minute a run starts; in between, zones only stop.
        running = [other for other in runs[:n + 1] if other["end"] > run["start"]]
        if len(running) > data["max_zones"] or sum(zones[other["zone"]]["flow"] for other in running) > data["max_flow"]:
            return "too many zones or too much flow at once"
        # Kind 1 (relation inside the output): a zone only waits for another one to end.
        if run["start"] > earliest and all(other["end"] != run["start"] for other in runs[:n]):
            return f"{run['zone']} waits though no run ends when it starts"
        earliest = run["start"]
    return None


def changes(data, rng):
    made = [("same", _same(data, rng)), ("off", _off(data, rng)), ("guests", _guests(data, rng)), ("full", _full(data, rng))]
    return [(name, changed) for name, changed in made if changed and _fits(changed)]


def _fits(data):
    return (len(data["rain"]) <= 60 and len(data["zones"]) <= 20 and 0 <= data["open"] < data["close"] <= 1440
            and data["max_zones"] <= 20 and data["max_flow"] <= 1000
            and len({zone["name"] for zone in data["zones"]}) == len(data["zones"])
            and all(1 <= zone["first_due"] <= 60 and 1 <= zone["minutes"] <= 600 for zone in data["zones"]))


def _minutes(length, percent):
    """The `minutes` of which `percent` percent, rounded up, are `length`, or None."""
    return next((m for m in range(max(1, length * 100 // percent - 2), min(600, length * 100 // percent + 2) + 1)
                 if -(-m * percent // 100) == length), None)


def _zone(name, minutes, first_due=1, interval=1, flow=1, covered=True):
    return {"name": name, "first_due": first_due, "interval": interval, "minutes": minutes, "flow": flow, "covered": covered}


def _same(data, rng):
    """Other names, time of day and unit of flow; dry days in front, days at the end, and a zone that is never due."""
    front, scale = rng.randint(0, 3), rng.choice([1, 2, 3])
    move = rng.randint(-min(data["open"], 100), min(1440 - data["close"], 100))
    names = rng.sample("abcdefghijklmnopqrstuvwxyz", len(data["zones"]))
    zones = [zone | {"name": name * rng.randint(1, 3), "first_due": zone["first_due"] + front, "flow": zone["flow"] * scale}
             for zone, name in zip(data["zones"], names)]
    rain = [0] * front + data["rain"] + [rng.choice([0, 2, 100]) for _ in range(rng.randint(0, 2))]
    if len(rain) < 60:
        zones.insert(rng.randint(0, len(zones)), _zone("neverdue", 10, first_due=len(rain) + 1))
    off_days = [day + front for day in data["off_days"]] + [day for day in range(1, front + 1) if rng.random() < 0.3]
    rng.shuffle(off_days)
    return data | {"rain": rain, "off_days": off_days, "zones": zones, "open": data["open"] + move,
                   "close": data["close"] + move, "max_flow": data["max_flow"] * scale + rng.randrange(scale)}


def _off(data, rng):
    """Rain days become off days too, or stop being off days."""
    wet = [day for day, rain in enumerate(data["rain"], 1) if rain >= data["rain_limit"]]
    if not wet:
        return None
    turned = set(rng.sample(wet, rng.randint(1, len(wet))))
    return data | {"off_days": sorted(turned ^ set(data["off_days"]))}


def _guests(data, rng):
    """Zones that can't take up any room: a minute too long, a minute too short to run, and two that come last on the last day."""
    window, least, percent, days = data["close"] - data["open"], data["min_run"], data["percent"], len(data["rain"])
    lost = data["minutes_per_mm"] * sum(data["rain"])
    flow, zones = rng.randint(1, data["max_flow"]), list(data["zones"])
    if minutes := _minutes(max(window, least) + 1, percent):
        zones.insert(rng.randint(0, len(zones)), _zone("guesttoolong", minutes, interval=rng.randint(1, 3), flow=flow))
    if least > 1 and (minutes := _minutes(least - 1, percent)):
        zones.insert(rng.randint(0, len(zones)), _zone("guestshort", minutes, flow=flow))
    if minutes := _minutes(least, percent):
        zones.append(_zone("guestleast", minutes, first_due=days, flow=flow))
    # Not covered, and due for the first time on the last day: all rain since day 1 counts.
    more = rng.choice([0, -1])
    if least + lost + more > 0 and (minutes := _minutes(least + lost + more, percent)):
        zones.append(_zone("guestwet" if more == 0 else "guestwetter", minutes, first_due=days, flow=flow, covered=False))
    return data | {"zones": zones}


def _full(data, rng):
    """A first zone that takes all the time there is on the first open day, with room of its own."""
    window = data["close"] - data["open"]
    minutes = _minutes(window, data["percent"])
    if window < data["min_run"] or not minutes:
        return None
    flow = rng.randint(1, 9)
    zones = [_zone("guestfull", minutes, interval=60, flow=flow), *data["zones"]]
    return data | {"zones": zones, "max_zones": data["max_zones"] + 1, "max_flow": data["max_flow"] + flow}


def _without_guests(row):
    return row | {"runs": [run for run in row["runs"] if not run["zone"].startswith("guest")],
                  "skipped": [name for name in row["skipped"] if not name.startswith("guest")],
                  "put_off": [name for name in row["put_off"] if not name.startswith("guest")]}


def compare(name, data, output, changed, changed_output):
    if name == "same":
        # Kind 3: names mean nothing; `open` and `close` moved alike move the runs; flows and `max_flow` in another unit change
        # nothing; days without rain in front, before any zone is due, move all days; later days have no effect on earlier
        # ones; a zone that isn't due in the period doesn't occur.
        others = [zone for zone in changed["zones"] if zone["name"] != "neverdue"]
        new = {zone["name"]: other["name"] for zone, other in zip(data["zones"], others)}
        front, move = others[0]["first_due"] - data["zones"][0]["first_due"], changed["open"] - data["open"]
        for old, row in zip(output, changed_output[front:]):
            want = {"day": old["day"] + front, "status": old["status"],
                    "runs": [{"zone": new[run["zone"]], "start": run["start"] + move, "end": run["end"] + move}
                             for run in old["runs"]],
                    "skipped": [new[zone] for zone in old["skipped"]], "put_off": [new[zone] for zone in old["put_off"]]}
            if row != want:
                return f"same: day {old['day']} changed"
        return None
    if name == "off":
        # Kind 3: "a day with `rain_limit` millimetres or more is a rain day, whether or not it is an off day": making it one, or
        # no longer one, changes its own status and nothing else.
        turned = set(data["off_days"]) ^ set(changed["off_days"])
        for old, row in zip(output, changed_output):
            status = old["status"] if old["day"] not in turned else "off" if old["day"] in changed["off_days"] else "rain"
            if row != old | {"status": status}:
                return f"off: day {old['day']} doesn't follow from other off days"
        return None
    if name == "guests":
        guests = {zone["name"] for zone in changed["zones"]} - {zone["name"] for zone in data["zones"]}
        for old, row in zip(output, changed_output):
            # Kind 3: zones that are skipped or put off don't affect the others, nor does one that comes last on the last day.
            if _without_guests(row) != old:
                return f"guests: zones that take up no room changed day {old['day']}"
            if row["status"] != "open":
                continue
            # Kind 3: a zone whose run is a minute too long for the whole day is put off on every open day.
            if "guesttoolong" in guests and "guesttoolong" not in row["put_off"]:
                return f"guests: a zone that can't fit is not put off on day {old['day']}"
            # Kind 3: a run time below `min_run` is skipped. As that counts as watering, a zone with interval 1 is due again.
            if "guestshort" in guests and "guestshort" not in row["skipped"]:
                return f"guests: a run time below `min_run` is not skipped on day {old['day']}"
        last = changed_output[-1]
        if last["status"] == "open":
            # Kind 3: a run time of exactly `min_run` is not skipped, with the rain of all days from day 1 on taken off for a
            # zone that is not covered and hasn't been watered. A minute less is.
            if {"guestleast", "guestwet"} & set(last["skipped"]):
                return "guests: a run time of exactly `min_run` is skipped"
            if "guestwetter" in guests and "guestwetter" not in last["skipped"]:
                return "guests: a run time that rain brings below `min_run` is not skipped"
        return None
    if name == "full":
        # Kind 3: "a run may end exactly at `close`". On the first open day the zone comes first of those due since day 1 that
        # fit at all, and has room of its own, so it runs from `open` to `close` and the others as before.
        for old, row in zip(output, changed_output):
            if _without_guests(row) != old:
                return f"full: a zone with room of its own changed day {old['day']}"
            if row["status"] == "open":
                if {"zone": "guestfull", "start": data["open"], "end": data["close"]} not in row["runs"]:
                    return "full: a run that takes all the time from `open` to `close` is missing"
                return None
        return None
    return None
