"""Properties of a right plan. Kind 1: facts about the output; 2: conserved totals; 3: the effect of a known change."""
import copy

KEYS = {"day", "status", "runs", "skipped", "put_off"}


def check(data, output):
    zones, days = data["zones"], len(data["rain"])
    index = {zone["name"]: i for i, zone in enumerate(zones)}
    # Kind 1, shape: "A list with one entry per day, day 1 first"; "exactly the keys shown"; "Numbers are integers".
    if type(output) is not list or len(output) != days:
        return "not a list with one entry per day"
    for number, entry in enumerate(output, start=1):
        if reason := _shape(entry, number, index):
            return f"day {number}: {reason}"
    # Kind 2: "`status` is `off` on every off day", so there are as many as the input has off days.
    if sum(entry["status"] == "off" for entry in output) != len(data["off_days"]):
        return "not as many off days as in the input"
    for entry in output:
        if reason := _day(data, zones, index, entry):
            return f"day {entry['day']}: {reason}"
    return _stops(data, output) or _over_time(data, output, index)


def _shape(entry, number, index):
    if type(entry) is not dict or entry.keys() != KEYS:
        return "not an object with the right keys"
    if type(entry["day"]) is not int or entry["day"] != number:
        return "wrong day number"
    if entry["status"] not in ("open", "off", "rain"):
        return "unknown status"
    if any(type(entry[key]) is not list for key in ("runs", "skipped", "put_off")):
        return "runs, skipped and put_off must be lists"
    for run in entry["runs"]:
        if type(run) is not dict or run.keys() != {"zone", "start", "end"}:
            return "a run is not an object with the right keys"
        if type(run["start"]) is not int or type(run["end"]) is not int:
            return "a time is not an integer"
    names = _listed(entry)
    # Kind 1, names that occur in the input, no repeats: "Each zone runs once"; a zone runs, is skipped or is put off.
    if any(type(name) is not str or name not in index for name in names):
        return "unknown zone"
    if len(set(names)) != len(names):
        return "a zone is listed twice"
    return None


def _day(data, zones, index, entry):
    names = _listed(entry)
    # Kind 1: "On days that are not open, the three lists are empty."
    if entry["status"] != "open" and names:
        return "zones are listed on a day that is not open"
    # Kind 1: "Nothing is watered on an off day", "Nothing is watered on a rain day".
    if entry["status"] == "open" and (entry["day"] in data["off_days"] or data["rain"][entry["day"] - 1] >= data["rain_limit"]):
        return "open on an off day or a rain day"
    # Kind 1, order: "`skipped` holds the names of the skipped zones, in the order of `zones`".
    places = [index[name] for name in entry["skipped"]]
    if places != sorted(places):
        return "skipped is not in the order of zones"
    runs, before = entry["runs"], None
    ends = {run["end"] for run in runs}
    for run in runs:
        zone = zones[index[run["zone"]]]
        # Kind 1, bounds: "the time of day between which zones may run".
        if not data["open"] <= run["start"] < run["end"] <= data["close"]:
            return "a run is outside the window"
        # Kind 1, order: "not before the start of any zone already placed on that day".
        if before is not None and run["start"] < before:
            return "a run starts before one that was placed earlier"
        before = run["start"]
        # Kind 1: a zone waits only for another to end: "another one can take its place at that minute".
        if run["start"] != data["open"] and run["start"] not in ends:
            return "a run starts neither at open nor when another ends"
        length = run["end"] - run["start"]
        # Kind 1, bound: "If the result is less than `min_run` minutes, the zone doesn't need to run."
        if length < data["min_run"]:
            return "a run is shorter than min_run"
        # Kind 1, lower bound only: "rounded up", and at most all the rain so far is taken off.
        rain = 0 if zone["covered"] else sum(data["rain"][:entry["day"]])
        if 100 * (length + data["minutes_per_mm"] * rain) < zone["minutes"] * data["percent"]:
            return "a run is shorter than percent and rain can make it"
        # Kind 1, bounds: "at no time ... more than `max_zones`", "at no time ... more than `max_flow` together".
        running = [other for other in runs if other["start"] <= run["start"] < other["end"]]
        if len(running) > data["max_zones"]:
            return "more than max_zones zones run at once"
        if sum(zones[index[other["zone"]]]["flow"] for other in running) > data["max_flow"]:
            return "the running zones draw more than max_flow"
    return None


def _stops(data, output):
    # Kind 1, upper bound: nothing is watered "on the `rain_delay` days that follow" a rain day, so no more days than that.
    left = 0
    for entry, amount in zip(output, data["rain"]):
        if amount >= data["rain_limit"]:
            left = data["rain_delay"]
        elif entry["status"] == "rain":
            left -= 1
            if left < 0:
                return f"day {entry['day']}: stopped by rain for more than rain_delay days"
    return None


def _over_time(data, output, index):
    zones = data["zones"]
    watered, waiting, lengths = {}, {}, {}  # by name: last day watered, first day put off since, covered run length
    late = []
    for entry in output:
        if entry["status"] != "open":
            continue
        day, names = entry["day"], _listed(entry)
        # Kind 1: "A zone that is due and isn't watered that day ... stays due until it is."
        if any(name not in names for name in late):
            return f"day {day}: a zone that was put off is not listed on the next open day"
        for name in names:
            zone = zones[index[name]]
            # Kind 1, bound: "A zone is due for the first time on day `first_due`."
            if day < zone["first_due"]:
                return f"day {day}: {name} is listed before first_due"
            # Kind 1, bound: "next due `interval` days after the day on which it was watered".
            if name in watered and day - watered[name] < zone["interval"]:
                return f"day {day}: {name} is listed less than interval days after its watering"
        for run in entry["runs"]:
            zone, length = zones[index[run["zone"]]], run["end"] - run["start"]
            # Kind 1: only rain changes a run time from day to day, and none is taken off a covered zone.
            if (zone["covered"] or not data["minutes_per_mm"]) and lengths.setdefault(run["zone"], length) != length:
                return f"day {day}: the run time of {run['zone']} changed without a reason"
        ran = [(run["zone"], run["end"] - run["start"]) for run in entry["runs"]]
        for turns in (ran, [(name, None) for name in entry["put_off"]]):
            for place, (second, short) in enumerate(turns):
                for first, long in turns[:place]:
                    if reason := _order(zones[index[first]], long, zones[index[second]], short, index, watered, waiting):
                        return f"day {day}: {first} comes before {second}, {reason}"
        for name in [*entry["skipped"], *(name for name, _ in ran)]:
            watered[name] = day
            waiting.pop(name, None)
        for name in entry["put_off"]:
            waiting.setdefault(name, day)
        late = entry["put_off"]
    return None


def _order(first, long, second, short, index, watered, waiting):
    """Why `first` can't have its turn before `second`, or None. Lengths are None where the output doesn't tell them."""
    a, b = watered.get(first["name"]), watered.get(second["name"])
    # Kind 1, order: "due since the earliest day first". One was put off before the other was watered or first due.
    since = waiting.get(second["name"])
    if since is not None and (a >= since if a is not None else first["first_due"] > since):
        return "which has waited longer"
    if a is None and b is None:
        one, two = first["first_due"], second["first_due"]
    elif a is not None and b is not None and first["interval"] == second["interval"]:
        one, two = a, b
    else:
        return None
    # Kind 1, order: "due since the earliest day first", for two first waterings or two equal intervals.
    if one > two:
        return "which has been due for longer"
    if one == two and long is not None:
        # Kind 1, order: "of zones due since the same day, the one with the longer run time first".
        if long < short:
            return "which runs longer"
        # Kind 1, order: "then in the order of `zones`".
        if long == short and index[first["name"]] > index[second["name"]]:
            return "which is earlier in zones"
    return None


def _listed(entry):
    return [*(run["zone"] for run in entry["runs"]), *entry["skipped"], *entry["put_off"]]


# --- changes ---------------------------------------------------------------------------------------------------------

def changes(data, rng):
    makers = [(_moved, 2), (_doubled, 7), (_dry_days, 4), (_idle, 3), (_rain, 4), (_earlier, 5), (_raised, 4), (_stopped, 4),
              (_beside, 7)]
    order = sorted(makers, key=lambda maker: rng.random() ** (1 / maker[1]), reverse=True)
    made = []
    for maker, _ in order:
        if result := maker(copy.deepcopy(data), rng):
            made.append(result)
        if len(made) == 3:
            break
    return made


def compare(name, data, output, changed, changed_output):
    kind, *numbers = name.split()
    return COMPARE[kind](data, output, changed, changed_output, *map(int, numbers))


def _base(zone, data):
    return (zone["minutes"] * data["percent"] + 99) // 100


def _wet(data, day):
    return data["rain"][day - 1] >= data["rain_limit"]


def _first_difference(output, other):
    return next(((one, two) for one, two in zip(output, other) if one != two), None)


# Kind 3, a shift, new names, a new order of `off_days`, and percent traded against minutes. The times move with the window,
# the names are replaced, "`off_days` is in no particular order", and `percent` percent of `minutes` stays the same.
def _moved(data, rng):
    size = data["close"] - data["open"]
    data["open"] = rng.randint(0, 1440 - size) if size < 1440 else 0
    data["close"] = data["open"] + size
    rng.shuffle(data["off_days"])
    names = sorted(zone["name"] for zone in data["zones"])
    swap = dict(zip(names, reversed(names)))
    for zone in data["zones"]:
        zone["name"] = swap[zone["name"]]
    options = []
    if data["percent"] % 2 == 0 and all(zone["minutes"] <= 300 for zone in data["zones"]):
        options.append((data["percent"] // 2, lambda minutes: minutes * 2))
    if data["percent"] <= 100 and all(zone["minutes"] % 2 == 0 for zone in data["zones"]):
        options.append((data["percent"] * 2, lambda minutes: minutes // 2))
    if options:
        data["percent"], trade = rng.choice(options)
        for zone in data["zones"]:
            zone["minutes"] = trade(zone["minutes"])
    return "moved", data


def _compare_moved(data, output, changed, other):
    names = {one["name"]: two["name"] for one, two in zip(data["zones"], changed["zones"])}
    return _same_plan(output, other, names, lambda minute: minute - data["open"] + changed["open"])


def _same_plan(output, other, names, clock):
    for one, two in zip(output, other):
        want = {
            "day": one["day"], "status": one["status"],
            "runs": [{"zone": names[run["zone"]], "start": clock(run["start"]), "end": clock(run["end"])} for run in one["runs"]],
            "skipped": [names[name] for name in one["skipped"]], "put_off": [names[name] for name in one["put_off"]],
        }
        if two != want:
            return f"day {one['day']}: the plan changed by more than the change of the input"
    return None


# Kind 3, a scale: run times, window, shortest run, rain and flows all doubled. A limit on whole numbers may then be one off
# the double on its loose side without letting anything else in. Every time after `open` doubles, and nothing else changes.
def _doubled(data, rng):
    size, zones = data["close"] - data["open"], data["zones"]
    old = [_base(zone, data) for zone in zones]
    if 2 * size > 1440 or data["min_run"] > 30:
        return None
    if data["percent"] <= 100:
        data["percent"] *= 2
    elif all(zone["minutes"] <= 300 for zone in zones):
        for zone in zones:
            zone["minutes"] *= 2
    else:
        return None
    if [_base(zone, data) for zone in zones] != [2 * minutes for minutes in old]:
        return None
    if max(data["rain"]) <= 50 and data["rain_limit"] <= 50:
        data["rain"] = [2 * amount for amount in data["rain"]]
        data["rain_limit"] = 2 * data["rain_limit"] - 1
    elif data["minutes_per_mm"] <= 10:
        data["minutes_per_mm"] *= 2
    else:
        return None
    data["min_run"] = 2 * data["min_run"] - 1
    data["open"] = min(data["open"], max(0, 1440 - 2 * size - 1))
    data["close"] = min(data["open"] + 2 * size + 1, 1440)
    if 2 * data["max_flow"] + 1 <= 1000:
        data["max_flow"] = 2 * data["max_flow"] + 1
        for zone in zones:
            zone["flow"] *= 2
    return "doubled", data


def _compare_doubled(data, output, changed, other):
    names = {zone["name"]: zone["name"] for zone in data["zones"]}
    return _same_plan(output, other, names, lambda minute: 2 * (minute - data["open"]) + changed["open"])


# Kind 3, changes on days on which nothing is watered anyway: an off day or a rain day, or a day before every `first_due`.
# - Rain moved between such a day and the next: "the rain of all days after the day of that watering, up to and including
#   the current day" keeps its total. Which days are rain days stays the same.
# - A rain day made an off day, or the other way round: "a rain day, whether or not it is an off day". Only its status changes.
# - Zones first due on such a day made first due the next day, where that leaves the order of the due days as it is: "for
#   whatever reason, stays due until it is".
def _dry_days(data, rng):
    limit, rain, zones, days = data["rain_limit"], data["rain"], data["zones"], len(data["rain"])
    first = min(zone["first_due"] for zone in zones)
    closed = [day for day in range(1, days + 1) if day in data["off_days"] or _wet(data, day)]
    done = False
    late = [day for day in closed if day < 60 and any(zone["first_due"] == day for zone in zones)
            and not any(zone["first_due"] == day + 1 for zone in zones)
            and all(zone["first_due"] >= day or zone["first_due"] + zone["interval"] > day + 1 for zone in zones)]
    if late:
        day = rng.choice(late)
        for zone in zones:
            if zone["first_due"] == day:
                zone["first_due"], done = day + 1, True
    for day in range(1, days):
        if day not in closed and day >= first:
            continue
        here, there = rain[day - 1], rain[day]
        out = min(here - (limit if here >= limit else 0), (100 if there >= limit else limit - 1) - there)
        back = min(there - (limit if there >= limit else 0), (100 if here >= limit else limit - 1) - here)
        options = [move for move in (out, -back) if move]
        if options and rng.random() < 0.7:
            move = rng.choice(options)
            rain[day - 1], rain[day], done = here - move, there + move, True
    for day in range(1, days + 1):
        if _wet(data, day) and rng.random() < 0.5:
            done = True
            if day in data["off_days"]:
                data["off_days"].remove(day)
            else:
                data["off_days"].append(day)
    return ("dry_days", data) if done else None


def _compare_dry_days(data, output, changed, other):
    turned = set(data["off_days"]) ^ set(changed["off_days"])
    for one, two in zip(output, other):
        if one["day"] in turned:
            one = {**one, "status": "off" if one["day"] in changed["off_days"] else "rain"}
        if one != two:
            return f"day {one['day']}: the plan changed, but only days without watering were changed"
    return None


# Kind 3, zones added that must not affect the others. One always runs less than `min_run`, and "is then skipped"; being due
# again the next day, it is skipped on every open day from `first_due` on. One is always longer than the window, so it "is put
# off ... and doesn't affect the zones after it"; it "stays due", so that is on every open day from `first_due` on.
def _idle(data, rng):
    zones, days = data["zones"], len(data["rain"])
    names = [name for name in ("m", "aa", "zz", "aaa", "zzz", *("q" * n for n in range(1, 13)), *("x" * n for n in range(1, 13)))
             if name not in {zone["name"] for zone in zones}]
    rng.shuffle(names)
    first = min(zone["first_due"] for zone in zones)
    size, before = data["close"] - data["open"], len(zones)
    long = [minutes for minutes in range(1, 601) if _base({"minutes": minutes}, data) >= max(size + 1, data["min_run"])]
    if long and len(zones) < 20:
        zones.insert(rng.randint(0, len(zones)), {
            "name": names.pop(), "first_due": rng.choice([1, first, rng.randint(1, days)]), "interval": rng.randint(1, 5),
            "minutes": rng.choice([long[0], long[-1]]), "flow": data["max_flow"], "covered": True})
    if _base({"minutes": 1}, data) < data["min_run"] and len(zones) < 20:
        zones.insert(rng.randint(0, len(zones)), {
            "name": names.pop(), "first_due": rng.randint(1, min(3, days)), "interval": 1, "minutes": 1,
            "flow": data["max_flow"], "covered": True})
    return ("idle", data) if len(zones) > before else None


def _compare_idle(data, output, changed, other):
    old = {zone["name"] for zone in data["zones"]}
    new = [zone for zone in changed["zones"] if zone["name"] not in old]
    for one, two in zip(output, other):
        rest = {**two, "skipped": [name for name in two["skipped"] if name in old],
                "put_off": [name for name in two["put_off"] if name in old]}
        if rest != one:
            return f"day {one['day']}: an added zone that never runs changed the plan of the others"
        for zone in new:
            key = "skipped" if _base(zone, changed) < data["min_run"] else "put_off"
            if one["status"] == "open" and one["day"] >= zone["first_due"] and zone["name"] not in two[key]:
                return f"day {one['day']}: the added zone {zone['name']} is not in {key}"
            # Its turn comes first if it has been due the longest and is longer than any other zone can be.
            if key == "put_off" and zone["name"] in two[key][1:] and all(
                    zone["first_due"] <= was["first_due"] and _base(zone, changed) > _base(was, data) for was in data["zones"]):
                return f"day {one['day']}: the added zone {zone['name']} is not the first in put_off"
    return None


# Kind 3, other rain on one day, still below `rain_limit`. No day before it changes. Each millimetre more takes
# `minutes_per_mm` off the next run of an uncovered zone, on that day or later, and off no run after that.
def _rain(data, rng):
    limit, days = data["rain_limit"], len(data["rain"])
    places = [day for day in range(1, days + 1) if not _wet(data, day)]
    if limit == 1 or not places:
        return None
    first = min(zone["first_due"] for zone in data["zones"])
    places = [day for day in places if day >= first - 1 and day <= max(first, days * 2 // 3)] or places
    day = rng.choice(places)
    old = data["rain"][day - 1]
    data["rain"][day - 1] = rng.choice([amount for amount in {0, 1, 2, old + 1, old - 1, limit - 1}
                                        if 0 <= amount < limit and amount != old])
    return f"rain {day}", data


def _compare_rain(data, output, changed, other, day):
    if output[:day - 1] != other[:day - 1]:
        return f"the plan changed before day {day}, on which the rain changed"
    if [entry["status"] for entry in output] != [entry["status"] for entry in other]:
        return "a status changed, but the rain days did not"
    if set(_listed(output[day - 1])) != set(_listed(other[day - 1])):
        return f"day {day}: other zones are due, but only the rain of that day changed"
    more = changed["rain"][day - 1] - data["rain"][day - 1]
    if output != other and (not data["minutes_per_mm"] or all(zone["covered"] for zone in data["zones"])):
        return "the plan changed, but rain shortens no run"
    for zone in data["zones"]:
        last = 0
        for (when, long), (again, now) in zip(_waterings(output, zone["name"]), _waterings(other, zone["name"])):
            if when != again:
                break
            less = data["minutes_per_mm"] * more if last < day <= when and not zone["covered"] else 0
            if long is not None and now is not None and long - now != less:
                return f"day {when}: the run time of {zone['name']} changed by {now - long}, not {-less}"
            if long is None and now is not None and less >= 0 or now is None and long is not None and less <= 0:
                return f"day {when}: {zone['name']} is skipped in only one plan, though its run time didn't change that way"
            last = when
    return None


def _waterings(output, name):
    """(day, run time) of each watering, with None for a skipped one."""
    found = []
    for entry in output:
        if name in entry["skipped"]:
            found.append((entry["day"], None))
        found += [(entry["day"], run["end"] - run["start"]) for run in entry["runs"] if run["zone"] == name]
    return found


# Kind 3, days added before day 1, in which zones have a watering exactly `interval` days before their old `first_due`. "After it
# has been watered, it is next due `interval` days after", so the old days follow unchanged. The added days are dry after the
# first of these waterings, and rain up to a watering doesn't count after it.
def _earlier(data, rng):
    zones, days = data["zones"], len(data["rain"])
    room = min(60 - days, 12)
    ready = [zone for zone in zones if 0 <= zone["interval"] - zone["first_due"] < room]
    if not ready:
        return None
    extra = 1 + max(zone["interval"] - zone["first_due"] for zone in ready)
    if any(zone["first_due"] + extra > 60 for zone in zones if zone not in ready):
        return None
    for zone in zones:
        zone["first_due"] += extra - (zone["interval"] if zone in ready else 0)
    front = [0] * extra
    if all(zone in ready or zone["covered"] for zone in zones):
        front[min(zone["first_due"] for zone in ready) - 1] = rng.randint(0, min(3, data["rain_limit"] - 1))
    data["rain"] = front + data["rain"]
    data["off_days"] = [day + extra for day in data["off_days"]]
    return f"earlier {extra}", data


def _compare_earlier(data, output, changed, other, extra):
    front, back = other[:extra], other[extra:]
    if any(entry["status"] != "open" for entry in front) or [e["status"] for e in back] != [e["status"] for e in output]:
        return "open days added in front changed a status"
    late = False
    for zone in changed["zones"]:
        if zone["first_due"] <= extra:
            entry = front[zone["first_due"] - 1]
            if zone["name"] not in _listed(entry):
                return f"day {entry['day']}: {zone['name']} is due on an open day, but not listed"
            again = zone["first_due"] + zone["interval"]
            if zone["name"] in entry["put_off"]:
                late = True  # not watered on that day after all, so the rest may differ
            elif again <= len(other) and other[again - 1]["status"] == "open" and zone["name"] not in _listed(other[again - 1]):
                return f"day {again}: {zone['name']} is not listed, interval days after its watering"
    if late:
        return None
    for one, two in zip(output, back):
        if two != {**one, "day": one["day"] + extra}:
            return f"day {two['day']}: not as on day {one['day']} without the added days and waterings"
    return None


# Kind 3, looser limits: a later `close`, a higher `max_zones` or `max_flow`. The first run that differs must use what was added:
# end after the old `close`, or start when more zones run, or more water is drawn, than was allowed before.
# With both of the last two out of reach, no zone has to wait for another. With a window that holds all run times one after the
# other, no zone "would end after `close`", so none is put off.
def _raised(data, rng):
    free = rng.random() < 0.2 and sum(zone["flow"] for zone in data["zones"]) <= 1000
    if not free and rng.random() < 0.3 and data["open"] + sum(_base(zone, data) for zone in data["zones"]) <= 1440:
        data["close"] = 1440
        return "raised", data
    data["close"] = min(1440, data["close"] + 1)
    data["max_zones"] = 20 if free else min(20, data["max_zones"] + 1)
    data["max_flow"] = 1000 if free else min(1000, data["max_flow"] + 1)
    return "raised", data


def _compare_raised(data, output, changed, other):
    flow = {zone["name"]: zone["flow"] for zone in data["zones"]}
    if changed["max_zones"] >= len(flow) and changed["max_flow"] >= sum(flow.values()):
        if any(run["start"] != entry["runs"][0]["start"] for entry in other for run in entry["runs"]):
            return "a zone still waits, though the limits are out of reach"
    if changed["close"] - changed["open"] >= sum(_base(zone, data) for zone in data["zones"]):
        if any(entry["put_off"] for entry in other):
            return "a zone is put off, though the window holds all zones one after the other"
    if [entry["status"] for entry in output] != [entry["status"] for entry in other]:
        return "a status changed with the limits"
    if not (found := _first_difference(output, other)):
        return None
    one, two = found
    where = f"day {one['day']}"
    if one["skipped"] != two["skipped"] or set(_listed(one)) != set(_listed(two)):
        return f"{where}: other zones are due or skipped, though only the limits changed"
    place = next((i for i, run in enumerate(two["runs"]) if one["runs"][i:i + 1] != [run]), None)
    if place is None:
        return f"{where}: less is placed with looser limits"
    run = two["runs"][place]
    running = [flow[old["zone"]] for old in two["runs"][:place + 1] if old["end"] > run["start"]]
    if run["end"] <= data["close"] and len(running) <= data["max_zones"] and sum(running) <= data["max_flow"]:
        return f"{where}: {run['zone']} runs differently with looser limits, but doesn't need them"
    return None


# Kind 3, changes that leave the rain stops as they are; only `status` is compared.
# - A dry off day put in: "Off days are not counted among these following days", so the other days keep their status.
# - Either: the rain days before a later rain day made dry, "its own delay is counted from that day", so from there on nothing
#   changes. Or: `rain_delay` one shorter, but the next day that is not an off day after each rain day made a rain day too.
def _stopped(data, rng):
    limit, days, off = data["rain_limit"], len(data["rain"]), data["off_days"]
    wet = [day for day in range(1, days + 1) if _wet(data, day)]
    if not wet:
        return None
    start = 1
    if len(wet) > 1 and (not data["rain_delay"] or rng.random() < 0.5):
        near = [two for one, two in zip(wet, wet[1:]) if two - one <= data["rain_delay"]]
        start = rng.choice(near or wet[1:])
        data["rain"] = [0 if day < start and day in wet else amount for day, amount in enumerate(data["rain"], start=1)]
    elif data["rain_delay"]:
        data["rain_delay"] -= 1
        for day in wet:
            after = next((later for later in range(day + 1, days + 1) if later not in off), None)
            if after and not _wet(data, after):
                data["rain"][after - 1] = limit
    place = 0
    if days < 60:
        place = min(days, rng.choice([day for day in wet if day >= start]) + rng.randint(1, 1 + data["rain_delay"]))
        data["rain"].insert(place - 1, 0)
        data["off_days"] = [day + (day >= place) for day in off] + [place]
    return f"stopped {start} {place}", data


def _compare_stopped(data, output, changed, other, start, place):
    after = [entry["status"] for entry in other]
    if place and after.pop(place - 1) != "off":
        return f"day {place}: the added off day is not off"
    for day in range(start, len(output) + 1):
        if output[day - 1]["status"] != after[day - 1]:
            return f"day {day}: its status changed, though the rain stop is the same"
    return None


# Kind 3, a zone added that runs through the whole window of the first open day, with one place and one litre per minute added
# for it. It is due since day 1 and the longest, so it is placed first, and what is left for the others is what they had before.
# It isn't due again. Only the days up to the first open day are compared.
def _beside(data, rng):
    zones, size = data["zones"], data["close"] - data["open"]
    minutes = next((minutes for minutes in range(1, 601) if _base({"minutes": minutes}, data) == size), None)
    if minutes is None or size < data["min_run"] or len(zones) > 19 or data["max_zones"] > 19 or data["max_flow"] > 999:
        return None
    if any(zone["first_due"] == 1 and _base(zone, data) > size for zone in zones):
        return None
    day = next((day for day in range(1, len(data["rain"]) + 1) if day not in data["off_days"] and not _wet(data, day)), 0)
    early = [zone["flow"] for zone in zones if zone["first_due"] <= day]
    if len(early) <= data["max_zones"] and sum(early) <= data["max_flow"]:
        return None  # nobody would have to wait
    names = {zone["name"] for zone in zones}
    name = next(a + b for a in "nxyz" for b in "abcdefgh" if a + b not in names)
    zones.insert(0, {"name": name, "first_due": 1, "interval": 60, "minutes": minutes, "flow": 1, "covered": True})
    data["max_zones"] += 1
    data["max_flow"] += 1
    return "beside", data


def _compare_beside(data, output, changed, other):
    added = {"zone": changed["zones"][0]["name"], "start": data["open"], "end": data["close"]}
    for one, two in zip(output, other):
        if one["status"] == "open":
            one = {**one, "runs": [added, *one["runs"]]}
        if one != two:
            return f"day {one['day']}: a zone that runs beside the others on its own place and water changed their plan"
        if one["status"] == "open":
            break
    return None


COMPARE = {
    "moved": _compare_moved, "doubled": _compare_doubled, "dry_days": _compare_dry_days, "idle": _compare_idle,
    "rain": _compare_rain, "earlier": _compare_earlier, "raised": _compare_raised, "stopped": _compare_stopped,
    "beside": _compare_beside,
}
