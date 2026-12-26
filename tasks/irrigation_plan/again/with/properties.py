"""Properties of a right answer for irrigation_plan. Each comment gives the kind (1, 2 or 3) and the rule of the spec."""
import copy

STATUSES = ("open", "off", "rain")


def _whole(value):
    return type(value) is int


def _shape(data, output):
    # Kind 1. Output: one entry per day, day 1 first, exactly the keys shown, integers, names of zones, nothing on days
    # that aren't open, and a zone has one place on a day.
    if type(output) is not list or len(output) != len(data["rain"]):
        return "not one entry per day"
    names = {zone["name"] for zone in data["zones"]}
    for number, entry in enumerate(output, start=1):
        if type(entry) is not dict or set(entry) != {"day", "status", "runs", "skipped", "put_off"}:
            return f"day {number}: not an object with the right keys"
        if not _whole(entry["day"]) or entry["day"] != number:
            return f"day {number}: wrong day number"
        if type(entry["status"]) is not str or entry["status"] not in STATUSES:
            return f"day {number}: unknown status"
        if any(type(entry[key]) is not list for key in ("runs", "skipped", "put_off")):
            return f"day {number}: runs, skipped and put_off must be lists"
        for run in entry["runs"]:
            if type(run) is not dict or set(run) != {"zone", "start", "end"}:
                return f"day {number}: a run without the right keys"
            if not _whole(run["start"]) or not _whole(run["end"]):
                return f"day {number}: a time that isn't an integer"
        listed = _listed(entry)
        if any(type(name) is not str or name not in names for name in listed):
            return f"day {number}: an unknown zone"
        if len(set(listed)) != len(listed):
            return f"day {number}: a zone is listed twice"
        if listed and entry["status"] != "open":
            return f"day {number}: zones on a day that isn't open"
    return None


def _listed(entry):
    return [run["zone"] for run in entry["runs"]] + entry["skipped"] + entry["put_off"]


def _status_bounds(data, output):
    heavy = 0
    stopped = 0
    for amount, entry in zip(data["rain"], output):
        day, status = entry["day"], entry["status"]
        heavy += amount >= data["rain_limit"]
        stopped += status == "rain"
        # Kind 1. Status `off` is for off days.
        if status == "off" and day not in data["off_days"]:
            return f"day {day}: off, but not an off day"
        # Kind 1. Nothing is watered on an off day, nor on a rain day.
        if status == "open" and (day in data["off_days"] or amount >= data["rain_limit"]):
            return f"day {day}: open on an off day or a rain day"
        # Kind 1, a bound. A rain day stops watering on that day and on `rain_delay` further days at most.
        if stopped > heavy * (1 + data["rain_delay"]):
            return f"day {day}: more days without watering than the rain days so far can cause"
    return None


def _window(data, entry, zones):
    day, runs = entry["day"], entry["runs"]
    previous = data["open"]
    for place, run in enumerate(runs):
        start, end = run["start"], run["end"]
        # Kind 1, bounds. A run is at least `min_run` long and lies between `open` and `close`.
        if end - start < data["min_run"]:
            return f"day {day}: a run shorter than min_run"
        if start < data["open"] or end > data["close"]:
            return f"day {day}: a run outside the opening time"
        # Kind 1, a bound. A seasonal setting up to 100 lengthens no run, and one up to 200 at most doubles it.
        if end - start > zones[run["zone"]]["minutes"] * (1 if data["percent"] <= 100 else 2):
            return f"day {day}: a run longer than the zone's minutes allow"
        # Kind 1, order. No start before the start of a zone already placed.
        if start < previous:
            return f"day {day}: a start before that of a zone already placed"
        # Kind 1. Room only appears when a run ends, so a later start is the end of a zone already placed.
        if start > previous and all(start != other["end"] for other in runs[:place]):
            return f"day {day}: a start at a minute at which nothing ends"
        previous = start
        # Kind 1, bounds. Never more than `max_zones` zones or `max_flow` at once.
        running = [other["zone"] for other in runs if other["start"] <= start < other["end"]]
        if len(running) > data["max_zones"]:
            return f"day {day}: too many zones at once"
        if sum(zones[name]["flow"] for name in running) > data["max_flow"]:
            return f"day {day}: too much flow at once"
    # Kind 1, a bound. A zone is only put off if its run would end after `close`; on a day without runs it has all the time.
    if not runs:
        for name in entry["put_off"]:
            if zones[name]["minutes"] * data["percent"] <= 100 * (data["close"] - data["open"]):
                return f"day {day}: a zone put off although it fits an empty day"
    return None


def _over_days(data, output, zones, place):
    watered = {}  # name: the day it last ran or was skipped
    waiting = {}  # name: the first day it was put off since then
    lengths = {}  # covered zones: the length of their runs
    used = dict.fromkeys(zones, 0)  # hundredths of minutes taken off a zone's runs so far
    pending = []
    fallen = 0
    for amount, entry in zip(data["rain"], output):
        fallen += amount
        if entry["status"] != "open":
            continue
        day, listed = entry["day"], _listed(entry)
        # Kind 1, order. `skipped` is in the order of `zones`.
        if entry["skipped"] != sorted(entry["skipped"], key=place.get):
            return f"day {day}: skipped is not in the order of zones"
        # Kind 1. A zone that is put off stays due, so it has a place on the next open day.
        if any(name not in listed for name in pending):
            return f"day {day}: a zone put off on the last open day is missing"
        for name in listed:
            # Kind 1, bounds. Not due before `first_due`, nor within `interval` days after it was watered or skipped.
            if day < zones[name]["first_due"]:
                return f"day {day}: a zone before its first due day"
            if name in watered and day < watered[name] + zones[name]["interval"]:
                return f"day {day}: a zone within its interval"

        size = {run["zone"]: run["end"] - run["start"] for run in entry["runs"]}
        for queue in ([run["zone"] for run in entry["runs"]], entry["put_off"]):
            for later, second in enumerate(queue):
                for first in queue[:later]:
                    # Kind 1, order. A zone put off before or on the day another was watered has been due for longer.
                    if second in waiting and first in watered and waiting[second] <= watered[first]:
                        return f"day {day}: a zone that waits since day {waiting[second]} comes too late"
                    fresh = first not in watered and second not in watered
                    # Kind 1, order. Of two zones not watered yet, the one first due earlier comes first.
                    if fresh and zones[first]["first_due"] > zones[second]["first_due"]:
                        return f"day {day}: a zone first due later comes first"
                    # Kind 1, order. Of two runs of zones due since the same day, the longer is first, then as in `zones`.
                    same = zones[first]["first_due"] == zones[second]["first_due"] if fresh else (
                        first in watered and watered[first] == watered.get(second)
                        and zones[first]["interval"] == zones[second]["interval"])
                    if same and first in size:
                        if size[first] < size[second]:
                            return f"day {day}: the shorter of two runs due since the same day comes first"
                        if size[first] == size[second] and place[first] > place[second]:
                            return f"day {day}: two equal runs are not in the order of zones"

        for name in [*size, *entry["skipped"]]:
            zone = zones[name]
            if zone["covered"] and name in size:
                # Kind 1. Rain doesn't change the run time of a covered zone, so its runs are equally long.
                if lengths.setdefault(name, size[name]) != size[name]:
                    return f"day {day}: a covered zone's runs differ in length"
            # Kind 2. Each millimetre of rain shortens one run of a zone at most, by `minutes_per_mm`: all that was taken
            # off a zone's runs so far is covered by all the rain so far, and is nothing under a roof.
            if name in size or not zone["covered"]:
                left = size.get(name, data["min_run"] - 1)
                used[name] += max(0, zone["minutes"] * data["percent"] - 100 * left)
                if used[name] > (0 if zone["covered"] else 100 * data["minutes_per_mm"] * fallen):
                    return f"day {day}: more taken off a zone's runs than the rain so far explains"
            watered[name] = day
            waiting.pop(name, None)
        for name in entry["put_off"]:
            waiting.setdefault(name, day)
        pending = entry["put_off"]
    return None


def _steps(data, output, zones):
    # Kind 1. Two runs of a zone differ by a whole number of millimetres times `minutes_per_mm`.
    first = {}
    for entry in output:
        for run in entry["runs"]:
            size = run["end"] - run["start"]
            apart = abs(first.setdefault(run["zone"], size) - size)
            if apart and (not data["minutes_per_mm"] or apart % data["minutes_per_mm"]):
                return f"day {entry['day']}: a run length that no whole millimetres of rain explain"
    return None


def check(data, output):
    """Why this output can't be right, or None."""
    reason = _shape(data, output) or _status_bounds(data, output)
    if reason:
        return reason
    zones = {zone["name"]: zone for zone in data["zones"]}
    place = {name: number for number, name in enumerate(zones)}
    for entry in output:
        if reason := _window(data, entry, zones):
            return reason
    return _over_days(data, output, zones, place) or _steps(data, output, zones)


# ---- changed inputs ----


def _heavy(data):
    return [day for day, amount in enumerate(data["rain"], start=1) if amount >= data["rain_limit"]]


def _write_out_percent(data):
    """The zones' minutes at the seasonal setting, with a setting of 100. False if that isn't allowed."""
    minutes = [-(-zone["minutes"] * data["percent"] // 100) for zone in data["zones"]]
    if max(minutes) > 600:
        return False
    for zone, value in zip(data["zones"], minutes):
        zone["minutes"] = value
    data["percent"] = 100
    return True


def _doubled(new, rng):
    # Kind 3, a scale and new names. All times twice as long, all rain and all flows doubled. The limits are doubled too,
    # and moved by the one unit that no doubled whole number can reach. The names and the order of `off_days` mean nothing.
    written = copy.deepcopy(new)
    small_rain = 2 * max(new["rain"]) <= 100 and new["rain_limit"] <= 50
    times = (_write_out_percent(written) and all(zone["minutes"] <= 300 for zone in written["zones"])
             and 2 * new["close"] + 1 <= 1440 and new["min_run"] <= 30 and (small_rain or new["minutes_per_mm"] <= 10))
    if times:
        new.update(written)
        for zone in new["zones"]:
            zone["minutes"] *= 2
        new["open"], new["close"], new["min_run"] = 2 * new["open"], 2 * new["close"] + 1, 2 * new["min_run"] - 1
        new["minutes_per_mm"] *= 2
    if small_rain and new["minutes_per_mm"] % 2 == 0:
        new["rain"] = [2 * amount for amount in new["rain"]]
        new["rain_limit"] = 2 * new["rain_limit"] - 1
        new["minutes_per_mm"] //= 2
    if 2 * new["max_flow"] + 1 <= 1000:
        new["max_flow"] = 2 * new["max_flow"] + 1
        for zone in new["zones"]:
            zone["flow"] *= 2
    names = sorted(zone["name"] for zone in new["zones"])
    other = dict(zip(names, reversed(names)))
    for zone in new["zones"]:
        zone["name"] = other[zone["name"]]
    rng.shuffle(new["off_days"])
    return "times doubled" if times else "amounts doubled"


def _percent(new, rng):
    # Kind 3, the same setting written differently. The seasonal minutes are whole, so they can be given with a setting of 100.
    return "percent written out" if new["percent"] != 100 and _write_out_percent(new) else None


def _zones_added(new, rng):
    # Kind 3, items added. A zone longer than the opening time and not shorter than
    # `min_run` is put off on every open day once it is due and doesn't
    # affect the others. A covered zone shorter than `min_run`, with an interval of 1, is skipped on each of them.
    if len(new["zones"]) > 18:
        return None
    names = {zone["name"] for zone in new["zones"]}
    free = [a + b for a in "amz" for b in "abcdefghijklmnopqrstuvwxyz" if a + b not in names]
    long_name, short_name = rng.sample(free, 2)
    firsts = [zone["first_due"] for zone in new["zones"]]
    added = []
    shortest = max(100 * (new["close"] - new["open"]) // new["percent"] + 1, -(-100 * new["min_run"] // new["percent"]))
    if shortest <= 600:
        added.append({"name": long_name, "first_due": rng.choice(firsts), "interval": rng.randint(1, 5),
                      "minutes": rng.choice([shortest, rng.randint(shortest, 600)]),
                      "flow": rng.choice([new["max_flow"], rng.randint(1, new["max_flow"])]), "covered": True})
    if new["percent"] <= 100 * (new["min_run"] - 1):
        added.append({"name": short_name, "first_due": rng.choice(firsts), "interval": 1, "minutes": 1,
                      "flow": rng.randint(1, new["max_flow"]), "covered": True})
    for zone in added:
        new["zones"].insert(rng.randint(0, len(new["zones"])), zone)
    return "zones added" if added else None


def _off_day_added(new, rng):
    # Kind 3. One more off day: nothing is watered on it. A rain day is one whether or not it is an off day.
    days = [day for day in range(1, len(new["rain"]) + 1) if day not in new["off_days"]]
    heavy = [day for day in _heavy(new) if day in days]
    if not days:
        return None
    new["off_days"].append(rng.choice(heavy if heavy and rng.random() < 0.6 else days))
    return "off day added"


def _off_day_inserted(new, rng):
    # Kind 3, a shift. A dry off day put between two days: off days don't count among the days of a delay. In front of
    # day 1, with every `first_due` a day later, the whole plan moves by a day.
    if len(new["rain"]) >= 60:
        return None
    heavy = _heavy(new)
    if heavy and rng.random() < 0.8:
        day = rng.choice(heavy) + 1
    else:
        day = rng.choice([1, rng.randint(1, len(new["rain"]) + 1)])
    if day == 1:
        if any(zone["first_due"] == 60 for zone in new["zones"]):
            return None
        for zone in new["zones"]:
            zone["first_due"] += 1
    new["rain"].insert(day - 1, 0)
    new["off_days"] = [off + (off >= day) for off in new["off_days"]] + [day]
    return "off day inserted"


def _rain_day_added(new, rng):
    # Kind 3. One more rain day before a rain day: the delay is counted from the later one.
    heavy = _heavy(new)
    pairs = [(day - back) for day in heavy for back in (1, 1, 2, 3) if day - back >= 1 and day - back not in heavy]
    if not pairs:
        return None
    new["rain"][rng.choice(pairs) - 1] = rng.randint(new["rain_limit"], 100)
    return "rain day added"


def _delay_longer(new, rng):
    # Kind 3. `rain_delay` one higher: the stop covers one more day that isn't an off day.
    if new["rain_delay"] == 10 or not _heavy(new):
        return None
    new["rain_delay"] += 1
    return "delay longer"


def _rain_moved(new, rng):
    # Kind 3. Rain moved between a day on which nothing can be watered and the next day: the rain since any watering is the
    # same on every day that counts, and no day becomes or stops being a rain day.
    rain, limit = new["rain"], new["rain_limit"]
    first = min(zone["first_due"] for zone in new["zones"])
    choices = []
    for i in range(len(rain) - 1):
        if not (i + 1 in new["off_days"] or rain[i] >= limit or i + 1 < first):
            continue
        ranges = [(limit, 100) if amount >= limit else (0, limit - 1) for amount in rain[i:i + 2]]
        total = rain[i] + rain[i + 1]
        low = max(ranges[0][0], total - ranges[1][1])
        high = min(ranges[0][1], total - ranges[1][0])
        choices += [(i, amount) for amount in {low, high} if amount != rain[i]]
    if not choices:
        return None
    i, amount = rng.choice(sorted(choices))
    rain[i], rain[i + 1] = amount, rain[i] + rain[i + 1] - amount
    return "rain moved"


def _limits_lifted(new, rng):
    # Kind 3. Room for all zones at once: every run starts at `open`, and nothing else changes while no zone is put off.
    total = sum(zone["flow"] for zone in new["zones"])
    if total > 1000 or len(new["zones"]) == 1:
        return None
    new["max_zones"], new["max_flow"] = len(new["zones"]), total
    return "limits lifted"


def _close_later(new, rng):
    # Kind 3. A later `close` matters only from the first run on that ends after the old one.
    if new["close"] == 1440:
        return None
    new["close"] = min(1440, new["close"] + rng.choice([1, 1, rng.randint(2, 60)]))
    return "close later"


def _min_run_lower(new, rng):
    # Kind 3. A lower `min_run` matters only from the first day on which a zone is no longer skipped, as its run
    # is shorter than the old one.
    if new["min_run"] == 1:
        return None
    new["min_run"] = rng.choice([new["min_run"] - 1, rng.randint(1, new["min_run"] - 1)])
    return "min_run lower"


def _zone_favoured(new, rng):
    # Kind 3, a new order. A zone moved to the front of `zones` and given more minutes: on the first day it has a place,
    # it comes no later in the order than before.
    if len(new["zones"]) == 1:
        return None
    zone = new["zones"].pop(rng.randrange(1, len(new["zones"])))
    zone["minutes"] = min(600, zone["minutes"] + rng.choice([0, rng.randint(1, 10), rng.randint(5, 40)]))
    new["zones"].insert(0, zone)
    return "zone favoured"


CHANGES = [(_doubled, 6), (_zones_added, 4), (_off_day_added, 4), (_rain_day_added, 3), (_off_day_inserted, 3),
           (_rain_moved, 3), (_limits_lifted, 2), (_delay_longer, 2), (_close_later, 1.5), (_min_run_lower, 1.5),
           (_zone_favoured, 1.5), (_percent, 1)]
PER_INPUT = 4


def changes(data, rng):
    """(name, changed input) pairs; `data` stays as it is."""
    order = sorted(CHANGES, key=lambda pair: rng.random() ** (1 / pair[1]), reverse=True)
    made = []
    for change, _ in order:
        new = copy.deepcopy(data)
        name = change(new, rng)
        if name:
            made.append((name, new))
        if len(made) == PER_INPUT:
            break
    return made


# ---- comparing the two outputs ----


def _same(old, new, what):
    for before, after in zip(old, new):
        if before != after:
            return f"day {before['day']}: {what}"
    return None


def _statuses(output):
    return [entry["status"] for entry in output]


def _compare_scaled(factor, data, output, changed, changed_output):
    # Kind 3: see _doubled and _percent.
    name = {zone["name"]: other["name"] for zone, other in zip(data["zones"], changed["zones"])}
    expected = [{
        "day": entry["day"], "status": entry["status"],
        "runs": [{"zone": name[run["zone"]], "start": factor * run["start"], "end": factor * run["end"]}
                 for run in entry["runs"]],
        "skipped": [name[zone] for zone in entry["skipped"]],
        "put_off": [name[zone] for zone in entry["put_off"]],
    } for entry in output]
    return _same(expected, changed_output, "not the same plan after a change of units and names")


def _compare_zones_added(data, output, changed, changed_output):
    # Kind 3: see _zones_added.
    known = {zone["name"] for zone in data["zones"]}
    added = [zone for zone in changed["zones"] if zone["name"] not in known]
    rest = []
    for entry in changed_output:
        rest.append({**entry, "skipped": [name for name in entry["skipped"] if name in known],
                     "put_off": [name for name in entry["put_off"] if name in known]})
        for zone in added:
            key = "skipped" if zone["minutes"] * changed["percent"] <= 100 * (changed["min_run"] - 1) else "put_off"
            if entry["status"] == "open" and entry["day"] >= zone["first_due"] and zone["name"] not in entry[key]:
                return f"day {entry['day']}: the added zone {zone['name']} is not in {key}"
    return _same(output, rest, "zones that never run changed the plan of the others")


def _compare_off_day_added(data, output, changed, changed_output):
    # Kind 3: see _off_day_added.
    day = next(day for day in changed["off_days"] if day not in data["off_days"])
    before, after = output[day - 1], changed_output[day - 1]
    if after["status"] != "off":
        return f"day {day}: not off, but an off day now"
    if data["rain"][day - 1] >= data["rain_limit"] or before["status"] == "open" and not _listed(before):
        return _same(output[:day - 1] + output[day:], changed_output[:day - 1] + changed_output[day:],
                     f"changed by an off day on day {day}, on which nothing happened anyway")
    if reason := _same(output[:day - 1], changed_output, f"changed by a later off day, day {day}"):
        return reason
    following = next((entry for entry in changed_output[day:] if entry["status"] == "open"), None)
    if following and any(name not in _listed(following) for name in _listed(before)):
        return f"day {following['day']}: a zone due on day {day}, now an off day, is missing"
    return None


def _compare_off_day_inserted(data, output, changed, changed_output):
    # Kind 3: see _off_day_inserted.
    day = changed["off_days"][-1]
    if changed_output[day - 1]["status"] != "off":
        return f"day {day}: not off, but an off day"
    rest = changed_output[:day - 1] + changed_output[day:]
    if day == 1:
        return _same(output, [{**entry, "day": entry["day"] - 1} for entry in rest], "changed by an off day before day 1")
    if _statuses(output) != _statuses(rest):
        return f"a dry off day put in as day {day} changed the status of other days"
    return _same(output[:day - 1], rest, "changed by a later off day")


def _compare_rain_day_added(data, output, changed, changed_output):
    # Kind 3: see _rain_day_added.
    day = next(i for i, pair in enumerate(zip(data["rain"], changed["rain"]), start=1) if pair[0] != pair[1])
    later = next(other for other in _heavy(data) if other > day)
    if _statuses(output)[later - 1:] != _statuses(changed_output)[later - 1:]:
        return f"a rain day {day} before the rain day {later} changed the status of days after both"
    return _same(output[:day - 1], changed_output, "changed by later rain")


def _compare_delay_longer(data, output, changed, changed_output):
    # Kind 3: see _delay_longer.
    ending = False
    for amount, before, after in zip(data["rain"], output, changed_output):
        ending = ending or amount >= data["rain_limit"]
        status = before["status"]
        if status == "open" and ending:
            status, ending = "rain", False
        if after["status"] != status:
            return f"day {before['day']}: a delay of one more day doesn't cover exactly one more day"
    return None


def _compare_limits_lifted(data, output, changed, changed_output):
    # Kind 3: see _limits_lifted.
    if any(run["start"] != changed["open"] for entry in changed_output for run in entry["runs"]):
        return "a run doesn't start at open although all zones may run at once"
    for before, after in zip(output, changed_output):
        if before["status"] != after["status"] or before["skipped"] != after["skipped"]:
            return f"day {before['day']}: status or skipped changed by more room"
        if before["put_off"]:
            return None
        sizes = [[(run["zone"], run["end"] - run["start"]) for run in entry["runs"]] for entry in (before, after)]
        if sizes[0] != sizes[1] or after["put_off"]:
            return f"day {before['day']}: other runs because of more room, though none was put off"
    return None


def _compare_close_later(data, output, changed, changed_output):
    # Kind 3: see _close_later.
    for before, after in zip(output, changed_output):
        first = next((i for i, run in enumerate(after["runs"]) if run["end"] > data["close"]), None)
        if first is None:
            if before != after:
                return f"day {before['day']}: changed by a later close, but no run ends after the old one"
            continue
        if before["status"] != after["status"] or before["skipped"] != after["skipped"]:
            return f"day {before['day']}: a later close changed status or skipped"
        if after["runs"][first]["zone"] not in before["put_off"]:
            return f"day {before['day']}: a run that only fits the later close was not put off before"
        if before["runs"][:first] != after["runs"][:first]:
            return f"day {before['day']}: a later close changed what comes before the first late run"
        return None
    return None


def _compare_min_run_lower(data, output, changed, changed_output):
    # Kind 3: see _min_run_lower.
    for before, after in zip(output, changed_output):
        if before["status"] != after["status"] or set(after["skipped"]) - set(before["skipped"]):
            return f"day {before['day']}: a lower min_run changed the status or made a zone skipped"
        released = set(before["skipped"]) - set(after["skipped"])
        if not released:
            if before != after:
                return f"day {before['day']}: changed by a lower min_run, though the same zones are skipped"
            continue
        if any(run["zone"] in released and run["end"] - run["start"] >= data["min_run"] for run in after["runs"]):
            return f"day {before['day']}: a zone was skipped although its run is not shorter than min_run"
        return None
    return None


def _compare_zone_favoured(data, output, changed, changed_output):
    # Kind 3: see _zone_favoured.
    name = changed["zones"][0]["name"]
    for before, after in zip(output, changed_output):
        if name not in _listed(before):
            if before != after:
                return f"day {before['day']}: changed by a zone that isn't due"
            continue
        old, new = ([run["zone"] for run in entry["runs"]] for entry in (before, after))
        if name in old and name in new and set(new[:new.index(name)]) & set(old[old.index(name):]):
            return f"day {before['day']}: a zone comes later although it runs longer and stands first"
        return None
    return None


def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    if name in ("times doubled", "amounts doubled", "percent written out"):
        return _compare_scaled(2 if name == "times doubled" else 1, data, output, changed, changed_output)
    if name == "rain moved":  # Kind 3: see _rain_moved.
        return _same(output, changed_output, "changed by rain moved to or from a day without watering")
    return {
        "zones added": _compare_zones_added, "off day added": _compare_off_day_added,
        "off day inserted": _compare_off_day_inserted, "rain day added": _compare_rain_day_added,
        "delay longer": _compare_delay_longer, "limits lifted": _compare_limits_lifted,
        "zone favoured": _compare_zone_favoured, "close later": _compare_close_later,
        "min_run lower": _compare_min_run_lower,
    }[name](data, output, changed, changed_output)
