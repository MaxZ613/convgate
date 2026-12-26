"""Properties for version_pick. Every change lists the releases of `data` in reverse, after any that it adds."""
from datetime import date

STAGES = ["preview", "beta", "rc", "", "fix"]
UNFINISHED = STAGES[:3]
FIRST, LAST = date(2000, 1, 1).toordinal(), date(2099, 12, 31).toordinal()


def _key(text):
    """A version as (four parts, place of the stage, counter), in the order of the spec."""
    number, _, stage = text.partition("-")
    parts = [int(part) for part in number.split(".")]
    name = stage.rstrip("0123456789")
    return tuple(parts + [0] * (4 - len(parts))), STAGES.index(name), int(stage[len(name):] or 1)


def _unfinished(key):
    return key[1] < 3


def _write(rng, key):
    """One of the ways to write a version."""
    number, stage, counter = key
    least = max([i + 1 for i in range(4) if number[i]], default=1)
    text = ".".join(map(str, number[:rng.randint(least, 4)]))
    if stage == 3:
        return text
    return f"{text}-{STAGES[stage]}{'' if counter == 1 and rng.random() < 0.5 else counter}"


def _day(text):
    return date.fromisoformat(text).toordinal()


def _text(day):
    return date.fromordinal(day).isoformat()


def _opened(limits):
    keys = [_key(limit["version"]) for limit in limits if limit["kind"] == "from"]
    return {key[0] for key in keys if _unfinished(key)}


# ---- one output

def check(data, output):
    # kind 1, shape: "Objects have exactly the keys shown. Numbers are integers"
    if type(output) is not dict or set(output) != {"offered", "pick"} or type(output["offered"]) is not list:
        return "not an object with a list offered and a pick"
    offered, pick = output["offered"], output["pick"]
    for entry in offered + ([] if pick is None else [pick]):
        if type(entry) is not dict or set(entry) != {"version", "build"}:
            return "an entry does not have exactly the keys version and build"
        if type(entry["version"]) is not str or type(entry["build"]) is not int:
            return "an entry has a value of the wrong type"

    # kind 1, names that occur in the input: "`version` is written as in `releases`"
    known = {(release["version"], release["build"]) for release in data["releases"]}
    rows = [(entry["version"], entry["build"]) for entry in offered]
    for row in rows:
        if row not in known:
            return f"{row} is not among the releases"

    # kind 1, no repeats: "`offered` lists all releases on offer"
    if len(set(rows)) != len(rows):
        return "a release is listed twice"

    # kind 1, order: "highest version first. Releases with equal versions are listed by `build`, lowest first"
    for first, second in zip(rows, rows[1:]):
        if _key(first[0]) < _key(second[0]):
            return f"{first} is listed before the higher version {second}"
        if _key(first[0]) == _key(second[0]) and first[1] > second[1]:
            return f"{first} is listed before the lower build {second}"

    if pick is not None:
        # kind 1, names that occur: "The pick is made among the releases on offer"
        if (pick["version"], pick["build"]) not in rows:
            return "the pick is not on offer"
        # kind 1, bound: "whose version is not lower than `current`"
        if data["current"] is not None and _key(pick["version"]) < _key(data["current"]):
            return "the pick is lower than current"
    return None


# ---- changed inputs

def _spread(rng, values, low, high, fixed):
    """An increasing map of `values` into low..high that keeps `fixed`."""
    moving = sorted(set(values) - {fixed})
    top = min(high, 30) if len(moving) <= 12 and rng.random() < 0.6 else high
    new = sorted(rng.sample(range(low, top + 1), len(moving)))
    return {fixed: fixed, **dict(zip(moving, new))}


def _restate(data, rng):
    """The same question in other words, with the releases still in their order.

    kind 3, new names in the same order: "each part compared as a whole number", "Parts that are not written count as 0",
        "ordered by the counter", "A stage without a counter has the counter 1", "the one with the highest `build`"
    kind 3, shift: "until more than `wait` days have passed from `released` to `today`"
    kind 3, new order: "`releases` and `limits` are in no particular order"
    """
    releases, limits = data["releases"], data["limits"]
    texts = [item["version"] for item in releases + limits] + ([] if data["current"] is None else [data["current"]])
    keys = [_key(text) for text in texts]
    parts = [_spread(rng, [key[0][0] for key in keys], 0, 999, None)]
    parts += [_spread(rng, [key[0][i] for key in keys], 1, 999, 0) for i in (1, 2, 3)]
    counters = _spread(rng, [key[2] for key in keys], 2, 99, 1)
    builds = _spread(rng, [release["build"] for release in releases], 1, 5000, None)

    def move(text, keep_length=False):
        number, stage, counter = _key(text)
        moved = tuple(parts[i][number[i]] for i in range(4))
        if keep_length:
            return ".".join(map(str, moved[:text.count(".") + 1]))
        return _write(rng, (moved, stage, counters[counter]))

    today = _day(data["today"])
    ages = [today - _day(release["released"]) for release in releases]
    oldest = max(ages, default=0)
    longer = rng.randint(-min([data["wait"], *ages]), min(365 - data["wait"], LAST - FIRST - oldest))
    if rng.random() < 0.5:
        longer = 0
    new_today = rng.randint(FIRST + max(0, oldest + longer), LAST)
    new_limits = [{"kind": limit["kind"], "version": move(limit["version"], limit["kind"] == "upto")} for limit in limits]
    rng.shuffle(new_limits)
    return {
        "releases": [{"version": move(release["version"]), "build": builds[release["build"]],
                      "released": _text(new_today - age - longer), "withdrawn": release["withdrawn"]}
                     for release, age in zip(releases, ages)],
        "limits": new_limits,
        "current": None if data["current"] is None else move(data["current"]),
        "today": _text(new_today),
        "wait": data["wait"] + longer,
    }


def _add(new, rng, key, age, withdrawn=False):
    """Adds a release whose build no other release has."""
    used = {release["build"] for release in new["releases"]}
    build = rng.choice([b for b in rng.sample(range(1, 10001), 101) if b not in used])
    day = max(FIRST, _day(new["today"]) - age)
    new["releases"].append({"version": _write(rng, key), "build": build, "released": _text(day), "withdrawn": withdrawn})


def _without_effect(new, rng):
    """Releases that a rule leaves out, as (version, age, withdrawn)."""
    keys = [_key(release["version"]) for release in new["releases"]]
    current = None if new["current"] is None else _key(new["current"])
    opened, wait = _opened(new["limits"]), new["wait"]
    old = wait + rng.randint(1, 100)
    found = []
    # kind 3, added without effect: "ruled out until more than `wait` days have passed"
    found += [(key, rng.choice([wait, wait, 0]), False) for key in keys + [current] if key and key[1] != 4]
    # kind 3, added without effect: "A withdrawn release is ruled out, unless its version is equal to `current`"
    found += [(key, old, True) for key in keys if key != current]
    # kind 3, added without effect: "An unfinished release is ruled out, unless one of the `from` limits ..."
    numbers = {key[0] for key in keys} | {_key(limit["version"])[0] for limit in new["limits"]}
    numbers |= {current[0]} if current else set()
    for number in sorted(opened):
        for i in range(4):
            if number[i] < 999:
                numbers.add(number[:i] + (number[i] + 1,) + number[i + 1:])
                numbers.add(number[:i] + (number[i] + 1,) + (0,) * (3 - i))
    found += [((number, rng.randint(0, 2), rng.choice([1, 2, 10])), old, False) for number in sorted(numbers - opened)]
    if current and _unfinished(current) and current[0] not in opened:
        found.append((current, old, True))

    outside = []
    for limit in new["limits"]:
        number, stage, counter = key = _key(limit["version"])
        kind = limit["kind"]
        if kind == "from":
            # kind 3, added without effect: "`from`: the release is `V` or higher"
            if counter > 1:
                outside.append((number, stage, counter - 1))
            if stage > 0:
                outside.append((number, stage - 1, 1))
            last = max([i for i in range(4) if number[i]], default=None)
            if last is not None:
                outside.append((number[:last] + (number[last] - 1,) + (rng.choice([0, 999]),) * (3 - last), rng.choice([3, 4]), 1))
        elif kind == "below":
            # kind 3, added without effect: "the release is lower than `V`", and "If `V` has no stage, unfinished versions ..."
            outside += [key, (number, 4, 99)]
            if stage == 3:
                outside.append((number, 2, 99))
                outside.append((number, rng.randint(0, 2), rng.choice([1, 5])))
        elif kind == "upto":
            # kind 3, added without effect: "cut to as many parts as are written in `V`, is `V` or lower"
            end = limit["version"].count(".")
            if number[end] < 999:
                outside.append((number[:end] + (number[end] + 1,) + (0,) * (3 - end), rng.choice([3, 3, 4]), 1))
        else:
            # kind 3, added without effect: "the release is not equal to `V`"
            outside.append(key)
    found += [(key, old, key == current and rng.random() < 0.5) for key in outside]
    return found, len(outside)


def _met_by_all(new, rng):
    """Limits that every release of `new` meets."""
    keys = sorted(_key(release["version"]) for release in new["releases"])
    if not keys:
        return []
    low, high = keys[0], keys[-1]
    # kind 3, added without effect: "cut to as many parts as are written in `V`, is `V` or lower"
    limits = [{"kind": "upto", "version": ".".join(map(str, high[0][:rng.randint(1, 4)]))}]
    # kind 3, added without effect: "the release is lower than `V`"
    if high < (high[0], 2, 99):
        limits.append({"kind": "below", "version": _write(rng, (high[0], 2, 99))})
    elif high < (high[0], 4, 99):
        limits.append({"kind": "below", "version": _write(rng, (high[0], 4, 99))})
    # kind 3, added without effect: "the release is `V` or higher"
    if not _unfinished(low) or low[0] in _opened(new["limits"]):
        limits.append({"kind": "from", "version": _write(rng, low)})
    # kind 3, added without effect: "the release is not equal to `V`"
    number, stage, counter = rng.choice(keys)
    for key in [(number, rng.randint(0, 4), 1), (number[:3] + (min(999, number[3] + 1),), 3, 1)]:
        if key not in keys:
            limits.append({"kind": "not", "version": _write(rng, key)})
    return limits


def _no_effect(new, rng):
    current = None if new["current"] is None else _key(new["current"])
    today, wait = _day(new["today"]), new["wait"]
    for release in new["releases"]:
        key = _key(release["version"])
        age = today - _day(release["released"])
        if key[1] == 4:
            # kind 3, changed without effect: "Releases with the stage `fix` don't have to wait"
            age = rng.choice([0, min(wait, today - FIRST)])
        else:
            # kind 3, changed without effect: "ruled out until more than `wait` days have passed"
            age = wait + 1 if age > wait else min(wait, today - FIRST)
        release["released"] = _text(today - age)
        if key == current:
            # kind 3, changed without effect: "A withdrawn release is ruled out, unless its version is equal to `current`"
            release["withdrawn"] = rng.random() < 0.7
    found, outside = _without_effect(new, rng)
    split = len(found) - outside
    chosen = rng.sample(found[:split], min(8, split)) + rng.sample(found[split:], min(5, outside))
    if rng.random() < 0.5:
        more = _met_by_all(new, rng)
        new["limits"] += rng.sample(more, min(len(more), 10 - len(new["limits"])))
    for key, age, withdrawn in chosen[:100 - len(new["releases"])]:
        _add(new, rng, key, age, withdrawn)
    return new


def _twins(new, rng):
    """Every release a second time, with a build above all others."""
    if not 1 <= len(new["releases"]) <= 50:
        return None
    new["releases"] += [{**release, "version": _write(rng, _key(release["version"])), "build": release["build"] + 5000}
                        for release in new["releases"]]
    return new


def _let_in(data):
    """The unfinished releases that meet every `from` limit and have the number of one."""
    froms = [_key(limit["version"]) for limit in data["limits"] if limit["kind"] == "from"]
    keys = [_key(release["version"]) for release in data["releases"]]
    return [key for key in keys if _unfinished(key) and key[0] in _opened(data["limits"]) and key >= max(froms)]


def _one_more_limit(new, rng):
    if not new["releases"] or len(new["limits"]) == 10:
        return None
    opened = _opened(new["limits"])
    keys = [_key(release["version"]) for release in new["releases"]]
    number, stage, counter = key = rng.choice(keys)
    kind = rng.choice(["from", "below", "below", "upto", "upto", "not"])
    inside = _let_in(new)
    if inside and rng.random() < 0.75:
        kind, number = "below", inside[0][0]
        key = rng.choice([(number, 3, 1), (number, 2, 99), (number, 4, 1)])
    elif kind == "from" and _unfinished(key) and number not in opened:
        key = number, 3, 1
    text = ".".join(map(str, number[:rng.randint(1, 4)])) if kind == "upto" else _write(rng, key)
    new["limits"].append({"kind": kind, "version": text})
    return new


def _open_number(new, rng):
    """A `from` limit with an unfinished version, and an unfinished release beside a finished one of that number."""
    if len(new["releases"]) == 100 or len(new["limits"]) == 10:
        return None
    keys = [_key(release["version"]) for release in new["releases"]]
    froms = {_key(limit["version"])[0] for limit in new["limits"] if limit["kind"] == "from"}
    nots = {_key(limit["version"]) for limit in new["limits"] if limit["kind"] == "not"}
    places = [i for i, key in enumerate(keys) if key[1] == 3 and key[0] not in froms]
    if not places:
        return None
    place = rng.choice(places)
    number = keys[place][0]
    if any(key[0] == number and _unfinished(key) for key in keys):
        bound = added = (number, 2, 99)
    else:
        bound, added = (number, 0, 1), (number, rng.randint(0, 2), rng.choice([1, 2, 10]))
    if added in keys or added in nots:
        return None
    _add(new, rng, added, _day(new["today"]) - _day(new["releases"][place]["released"]))
    new["limits"].append({"kind": "from", "version": _write(rng, bound)})
    return new, place


def _new_line(new, rng):
    """A release on offer in a line that no release has."""
    if len(new["releases"]) == 100 or _day(new["today"]) - FIRST <= new["wait"]:
        return None
    lines = {_key(release["version"])[0][0] for release in new["releases"]}
    limits = [(limit["kind"], _key(limit["version"])[0][0]) for limit in new["limits"]]
    low = max([line + 1 for kind, line in limits if kind == "from"], default=0)
    high = min([line - 1 for kind, line in limits if kind in ("below", "upto")], default=999)
    free = [line for line in range(low, high + 1) if line not in lines and ("not", line) not in limits]
    if not free:
        return None
    near = [line for line in free if line - 1 in lines or line + 1 in lines]
    line = rng.choice(rng.choice([free[:1], free[-1:], near or free, free]))
    number = line, rng.choice([0, 1, 10]), rng.choice([0, 0, 2]), 0
    if rng.random() < 0.3:
        _add(new, rng, (number, 4, 1), 0)
    else:
        _add(new, rng, (number, 3, 1), new["wait"] + 1)
    return new


def _new_fix(new, rng):
    """A release with the stage `fix`, out today, of a number that another release has."""
    if len(new["releases"]) == 100:
        return None
    keys = [_key(release["version"]) for release in new["releases"]]
    belows = {_key(limit["version"])[0] for limit in new["limits"] if limit["kind"] == "below"}
    nots = {_key(limit["version"]) for limit in new["limits"] if limit["kind"] == "not"}
    places = []
    for i, key in enumerate(keys):
        top = max(k[2] if k[1] == 4 else 0 for k in keys if k[0] == key[0])
        added = key[0], 4, top + 1
        if key[0] not in belows and added not in nots and top < 99:
            places.append((i, added))
    if not places:
        return None
    place, added = rng.choice(places)
    _add(new, rng, added, 0)
    return new, place


def _other_current(data, rng):
    if not data["releases"]:
        return None
    gone = {_key(release["version"]) for release in data["releases"] if release["withdrawn"]}
    now = None if data["current"] is None else _key(data["current"])
    keys = sorted({_key(release["version"]) for release in data["releases"]} - gone - {now})
    if now in gone or not keys:
        return None
    return {**data, "releases": [dict(release) for release in data["releases"]],
            "limits": [dict(limit) for limit in data["limits"]], "current": _write(rng, rng.choice(keys))}


OTHERS = {"twins": _twins, "one more limit": _one_more_limit, "open a number": _open_number, "new line": _new_line,
          "new fix": _new_fix}


def changes(data, rng):
    found = []

    def keep(name, new):
        place = None
        if type(new) is tuple:
            new, place = new
        if new is not None:
            new["releases"].reverse()
            found.append((name if place is None else f"{name}:{place}", new))

    keep("no effect", _no_effect(_restate(data, rng), rng))
    names = rng.sample([*OTHERS, "new line", "one more limit", "other current"], 8)
    if _let_in(data) and rng.random() < 0.6:
        names.insert(0, "one more limit")
    for name in names:
        if len(found) == 3:
            break
        if any(name == other.partition(":")[0] for other, _ in found):
            continue
        keep(name, _other_current(data, rng) if name == "other current" else OTHERS[name](_restate(data, rng), rng))
    return found


# ---- two outputs

def _places(data, output):
    """The output with every release as its place in `releases`."""
    place = {(release["version"], release["build"]): i for i, release in enumerate(data["releases"])}
    pick = output["pick"]
    return ([place[entry["version"], entry["build"]] for entry in output["offered"]],
            None if pick is None else place[pick["version"], pick["build"]])


def _meets(key, limit):
    bound = _key(limit["version"])
    if limit["kind"] == "from":
        return key >= bound
    if limit["kind"] == "below":
        return key < bound and not (bound[1] == 3 and _unfinished(key) and key[0] == bound[0])
    if limit["kind"] == "upto":
        length = limit["version"].count(".") + 1
        return key[0][:length] <= bound[0][:length]
    return key != bound


def compare(name, data, output, changed, changed_output):
    name, _, place = name.partition(":")
    before, pick = _places(data, output)
    releases = changed["releases"][::-1]
    after, new_pick = _places({"releases": releases}, changed_output)
    keys = [_key(release["version"]) for release in releases]
    current = None if changed["current"] is None else _key(changed["current"])
    size = len(data["releases"])
    added = size  # the place of the one release that was added
    kept = [i for i in after if i < size]

    if name == "no effect":
        # kind 3: the rules quoted at _restate, _no_effect, _without_effect and _met_by_all leave the answer as it is
        if after != before:
            return "a change without effect changed what is on offer"
        if new_pick != pick:
            return "a change without effect changed the pick"

    elif name == "twins":
        # kind 3, items added: no rule for being on offer looks at `build`
        if set(after) != {*before, *(i + size for i in before)}:
            return "a release and its copy with another build are not both on offer or both not"
        # kind 3, items added: "Of releases with equal versions, the one with the highest `build` is picked"
        if new_pick != (None if pick is None else pick + size):
            return "the pick did not move to its copy with the higher build"

    elif name == "one more limit":
        # kind 3, a limit added: "A release has to meet all limits", so only those that don't meet the new one go
        limit = changed["limits"][-1]
        if after != [i for i in before if _meets(keys[i], limit)]:
            return f"the added limit {limit} did not take away exactly the releases that don't meet it"
        # kind 3, a limit added: the pick is the highest of its line, and stays that when others go
        if pick is None and new_pick is not None or pick in after and new_pick != pick:
            return "the pick changed although it is still on offer"

    elif name == "open a number":
        # kind 3, a `from` limit and a release added: "unless one of the `from` limits has an unfinished version with the
        # same number as the release", and "`from`: the release is `V` or higher"
        bound = _key(changed["limits"][-1]["version"])
        if kept != [i for i in before if keys[i] >= bound]:
            return "the added `from` limit did not take away exactly the lower releases"
        if int(place) in before:
            if added not in after:
                return "an unfinished release is not on offer although a `from` limit lets its number in"
            # kind 3, a release added: "the highest version is picked", and the added one is below another of its number
            if pick is None and new_pick is not None or pick in after and new_pick != pick:
                return "the pick changed although it is still on offer"

    elif name == "new line":
        # kind 3, a release added: it meets all limits, is finished, is not withdrawn and has waited or doesn't have to
        if kept != before or added not in after:
            return "a release added in a new line is not on offer, or changed what else is"
        # kind 3, a release added: "the lowest line that has a release taking part", or the highest if `current` is null
        line = keys[added][0][0]
        if current is not None and keys[added] < current:
            taken = False
        elif pick is None:
            taken = True
        else:
            own = keys[pick][0][0]
            taken = line > own if current is None else line < own
        if new_pick != (added if taken else pick):
            return "the pick is wrong after a release was added in a new line"

    elif name == "new fix":
        # kind 3, a release added: "Releases with the stage `fix` don't have to wait"
        if kept != before:
            return "an added release changed what else is on offer"
        beside = int(place)
        if beside in before:
            if added not in after:
                return "an added fix is not on offer although a lower version of its number is"
            # kind 3, a release added: "Within that line, the highest version is picked"
            if current is None or keys[beside] >= current:
                if pick is None:
                    return "no pick although a release takes part"
                higher = keys[added][0][0] == keys[pick][0][0] and keys[added] > keys[pick]
                if new_pick != (added if higher else pick):
                    return "the pick is wrong after a fix was added"
            elif keys[added] < current and new_pick != pick:
                return "a release lower than current changed the pick"
        elif added not in after and new_pick != pick:
            return "a release that is not on offer changed the pick"

    elif name == "other current":
        # kind 3, another `current`: "`offered` lists all releases on offer, those lower than `current` included"
        if after != before:
            return "another current changed what is on offer"
        old = None if data["current"] is None else _key(data["current"])
        if old is None:
            # kind 3, `current` no longer null: "the pick comes from the lowest line", before from the highest
            if pick is not None and keys[pick] >= current:
                if new_pick is None:
                    return "no pick although a release takes part"
                if keys[new_pick][0][0] > keys[pick][0][0]:
                    return "the pick moved to a higher line"
                if keys[new_pick][0][0] == keys[pick][0][0] and new_pick != pick:
                    return "the pick changed within its line"
        else:
            # kind 3, another `current`: "among the releases on offer whose version is not lower than `current`"
            low, high = (pick, new_pick) if old < current else (new_pick, pick)
            if low is None and high is not None or low is not None and keys[low] >= max(old, current) and low != high:
                return "the pick changed although it takes part for both"
    return None
