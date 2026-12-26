"""Properties of version_pick that need no reference answer.

Kinds: 1 = a fact about the output, 2 = a conserved total, 3 = the known effect of a change to the input.
"""
import re
from datetime import date, timedelta

VERSION = re.compile(r"([0-9.]+)(?:-([a-z]+)([0-9]*))?")
RANKS = {"preview": 0, "beta": 1, "rc": 2, None: 3, "fix": 4}
STAGES = {rank: stage for stage, rank in RANKS.items()}
PLAIN, FIX = 3, 4
FIRST_DAY, LAST_DAY = date(2000, 1, 1), date(2099, 12, 31)
LARGEST = 1000**4 - 1


# --- Versions ---

def _key(text):
    """(number, stage, counter), which sorts as the section Versions says."""
    number, stage, counter = VERSION.fullmatch(text).groups()
    parts = [int(part) for part in number.split(".")]
    return tuple(parts + [0] * (4 - len(parts))), RANKS[stage], int(counter or 1)


def _spell(key, rng):
    """One of the ways to write the version."""
    number, rank, counter = key
    needed = max([i + 1 for i in range(4) if number[i]] or [1])
    text = ".".join(map(str, number[:rng.randint(needed, 4)]))
    if rank != PLAIN:
        text += f"-{STAGES[rank]}" + ("" if counter == 1 and rng.random() < 0.5 else str(counter))
    return text


def _step(number, by):
    """The number `by` places further on, or None beyond the ends."""
    value = 0
    for part in number:
        value = value * 1000 + part
    value += by
    if not 0 <= value <= LARGEST:
        return None
    return tuple(value // 1000**i % 1000 for i in (3, 2, 1, 0))


def _raise_part(number, i):
    """The number with part i one higher and zeros after it, or None if there is no room."""
    return (*number[:i], number[i] + 1, *[0] * (3 - i)) if number[i] < 999 else None


def _named(data, kind):
    return [_key(limit["version"]) for limit in data["limits"] if limit["kind"] == kind]


def _opened(data):
    """The numbers of the unfinished versions in `from` limits."""
    return {key[0] for key in _named(data, "from") if key[1] < PLAIN}


def _current(data):
    return None if data["current"] is None else _key(data["current"])


def _age(data, release):
    return (date.fromisoformat(data["today"]) - date.fromisoformat(release["released"])).days


def _day(data, age):
    """The day `age` days before today, or the first day there is."""
    today = date.fromisoformat(data["today"])
    return (today - timedelta(days=min(age, (today - FIRST_DAY).days))).isoformat()


# --- The output alone and against the input ---

def check(data, output):
    # Kind 1, shape. Output: "Objects have exactly the keys shown. Numbers are integers".
    if type(output) is not dict or set(output) != {"offered", "pick"}:
        return "the output does not have exactly the keys offered and pick"
    if type(output["offered"]) is not list:
        return "offered is not a list"
    for entry in output["offered"] + ([] if output["pick"] is None else [output["pick"]]):
        if type(entry) is not dict or set(entry) != {"version", "build"}:
            return "an entry does not have exactly the keys version and build"
        if type(entry["version"]) is not str or type(entry["build"]) is not int:
            return "an entry has a version that is no text or a build that is no whole number"
    # Kind 1, names that occur in the input. Output: "`version` is written as in `releases`".
    known = {(release["version"], release["build"]) for release in data["releases"]}
    offered = _pairs(output)
    for pair in offered:
        if pair not in known:
            return f"{pair} is not among the releases"
    # Kind 1, no repeats. Output: "`offered` lists all releases on offer".
    if len(set(offered)) != len(offered):
        return "a release is offered twice"
    # Kind 1, order. Output: "highest version first. Releases with equal versions are listed by `build`, lowest first".
    for (one, build), (two, next_build) in zip(offered, offered[1:]):
        if _key(one) < _key(two):
            return f"{one} is listed before the higher {two}"
        if _key(one) == _key(two) and build > next_build:
            return f"builds {build} and {next_build} of equal versions are in the wrong order"
    pick = _pick(output)
    if pick is not None:
        # Kind 1, names that occur. The pick: "made among the releases on offer".
        if pick not in offered:
            return "the pick is not on offer"
        # Kind 1, bound. The pick: "whose version is not lower than `current`".
        if data["current"] is not None and _key(pick[0]) < _current(data):
            return "the pick is lower than current"
    return None


def _pairs(output):
    return [(entry["version"], entry["build"]) for entry in output["offered"]]


def _pick(output):
    return None if output["pick"] is None else (output["pick"]["version"], output["pick"]["build"])


# --- Changes ---

def changes(data, rng):
    made = [("rewritten", _rewritten(data, rng)), ("idle releases", _idle(data, rng))]
    others = [("related releases", _related), ("one release", _one_release), ("one limit", _one_limit),
              ("other current", _other_current)]
    made += [(name, change(data, rng)) for name, change in rng.sample(others, 2)]
    return [(name, changed) for name, changed in made if changed is not None]


def compare(name, data, output, changed, changed_output):
    return COMPARE[name](data, output, changed, changed_output)


# Kind 3, a change without effect: the same question written in another way. The parts of it, each with its rule:
#   order      Input: "`releases` and `limits` are in no particular order"
#   spelling   Versions: "Two versions are equal if neither is lower than the other, however they are written"
#   shift      Versions are only compared part by part and by counter, so adding the same to a part (or to the counter) of all
#              versions keeps every comparison; an `upto` limit has only its written parts, the others "don't matter"
#   builds     only compared with each other
#   days       "until more than `wait` days have passed": only which side of the wait a release is on counts, and
#              "Releases with the stage `fix` don't have to wait"
#   withdrawn  "unless its version is equal to `current`": there the flag makes no difference
#   limits     "A release has to meet all limits": a limit that follows from another one, or that no release fails, adds nothing;
#              below a V without a stage is below V-preview, as unfinished versions with V's number don't meet it either
def _rewritten(data, rng):
    limits = _same_limits(data, rng)
    current = _current(data)
    keys = [_key(release["version"]) for release in data["releases"]]

    everything = keys + [key for _, key, _ in limits] + ([current] if current else [])
    move = [0, 0, 0, 0]
    for i in range(4):
        used = [key[0][i] for key in everything] or [0]
        if rng.random() < (0.7, 0.4, 0.15, 0.1)[i]:
            steps = [1, 2, 7, 9 - max(used), 10 - max(used), 10 - min(used), 99 - min(used), -min(used), 999 - max(used)]
            move[i] = rng.choice([step for step in steps if -min(used) <= step <= 999 - max(used)] or [0])
    counters = [key[2] for key in everything if key[1] != PLAIN] or [1]
    more = rng.choice([0, 0, 1, 8, 9]) if max(counters) <= 90 else 0

    def moved(key):
        number, rank, counter = key
        return tuple(part + by for part, by in zip(number, move)), rank, counter if rank == PLAIN else counter + more

    wait = rng.choice([data["wait"], 0, 1, 30, 59, 365, rng.randint(0, 365)])
    today = rng.choice([date(rng.randint(2002, 2099), rng.choice([1, 3, 12]), rng.randint(1, 31)),
                        date(2002, 1, 1) + timedelta(days=rng.randint(0, 35_000))])
    top = max((release["build"] for release in data["releases"]), default=1)
    low = min((release["build"] for release in data["releases"]), default=1)
    build_move = rng.choice([0, 1 - low, rng.randint(0, 10_000 - top), min(10_000 - top, 9)])
    releases = []
    for release, key in zip(data["releases"], keys):
        if key[1] == FIX:
            age = rng.choice([0, wait, wait + 1, rng.randint(0, 365)])
        elif _age(data, release) > data["wait"]:
            age = wait + rng.choice([1, 1, 1, 2, 200])
        else:
            age = rng.choice([wait, wait, rng.randint(0, wait)])
        withdrawn = release["withdrawn"]
        if key == current:
            withdrawn = rng.random() < 0.6
        releases.append({"version": _spell(moved(key), rng), "build": release["build"] + build_move,
                         "released": (today - timedelta(days=age)).isoformat(), "withdrawn": withdrawn})
    rng.shuffle(releases)
    rng.shuffle(limits)
    written = []
    for kind, key, parts in limits:
        key = moved(key)
        written.append({"kind": kind, "version": ".".join(map(str, key[0][:parts])) if kind == "upto" else _spell(key, rng)})
    return {"releases": releases, "limits": written, "current": _spell(moved(current), rng) if current else None,
            "today": today.isoformat(), "wait": wait}


def _same_limits(data, rng):
    """(kind, version, parts written) of limits that ask the same as those of data."""
    limits, extra = [], []
    for limit in data["limits"]:
        kind, key, parts = limit["kind"], _key(limit["version"]), limit["version"].split("-")[0].count(".") + 1
        number, rank, counter = key
        if kind == "from":  # a lower and finished version asks less and names no unfinished one
            filled = [i for i in range(4) if number[i]]
            if filled:
                i = rng.choice(filled)
                lower = (*number[:i], number[i] - 1, *[0] * (3 - i))
                extra.append(("from", (lower, rng.choice([PLAIN, FIX]), 1), 4))
        elif kind == "below":
            higher = _raise_part(number, rng.randint(0, 3))
            if higher:
                extra.append(("below", (higher, rng.randint(0, 4), 1), 4))
            if (rank == PLAIN or (rank, counter) == (0, 1)) and rng.random() < 0.5:
                key = number, PLAIN - rank, 1
        elif kind == "upto":
            higher = _raise_part(number, rng.randint(0, parts - 1))
            if higher:
                extra.append(("upto", (higher, PLAIN, 1), parts))
        extra.append((kind, key, parts))
        limits.append((kind, key, parts))
    present = {_key(release["version"]) for release in data["releases"]}
    for number, _, _ in sorted(present):
        absent = number, rng.randint(0, 4), 1
        if absent not in present:
            extra.append(("not", absent, 4))
    extra = [(kind, (key[0], key[1], 1 if key[1] == PLAIN else key[2]), parts) for kind, key, parts in extra]
    return limits + rng.sample(extra, min(len(extra), 10 - len(limits), rng.randint(0, 4)))


def _compare_rewritten(data, output, changed, changed_output):
    # Every part of the change keeps the order by version and build, so the n-th release stays the n-th.
    if _places(data, output) != _places(changed, changed_output):
        return "the same question, written in another way, gets another answer"
    return None


def _places(data, output):
    order = sorted((_key(release["version"]), release["build"]) for release in data["releases"])
    place = {release: i for i, release in enumerate(order)}
    pick = _pick(output)
    return [place[_key(v), b] for v, b in _pairs(output)], None if pick is None else place[_key(pick[0]), pick[1]]


# Kind 3, items added that must have no effect: releases that one rule of the spec rules out, whatever else holds.
def _idle(data, rng):
    current, opened = _current(data), _opened(data)
    keys = [_key(release["version"]) for release in data["releases"]]
    groups = []

    # Limits: "`not`: the release is not equal to `V`".
    groups.append(_named(data, "not"))
    # Limits: "`from`: the release is `V` or higher".
    lower = []
    for number, rank, counter in _named(data, "from"):
        if rank != PLAIN and counter > 1:
            lower.append((number, rank, counter - 1))
        if rank > 0:
            lower.append((number, rank - 1, 1))
        for by in (1, 1000, 1000**2, 1000**3):
            if before := _step(number, -by):
                lower.append((before, rng.choice([PLAIN, FIX]), 1))
    groups.append(lower)
    # Limits: "`below`: the release is lower than `V`. If `V` has no stage, unfinished versions with the same number as `V`
    # don't meet the limit either".
    higher = []
    for number, rank, counter in _named(data, "below"):
        higher += [(number, rank, counter), (number, FIX, 99)]
        if rank == PLAIN:
            higher += [(number, 0, 1), (number, rng.randint(0, 2), rng.randint(1, 99))]
    groups.append(higher)
    # Limits: "`upto`: the release's number, cut to as many parts as are written in `V`, is `V` or lower".
    beyond = []
    for limit in data["limits"]:
        if limit["kind"] == "upto":
            if after := _raise_part(_key(limit["version"])[0], limit["version"].count(".")):
                beyond += [(after, PLAIN, 1), (after, FIX, 1)]
    groups.append(beyond)
    # Releases on offer: "An unfinished release is ruled out, unless one of the `from` limits has an unfinished version with the
    # same number as the release".
    near = {key[0] for key in keys + _named(data, "from") + _named(data, "below") + ([current] if current else [])}
    for number in sorted(opened):
        near |= {_raise_part(number, i) for i in range(4)}
    closed = [(number, rng.randint(0, 2), rng.choice([1, 2, 99])) for number in sorted(near - {None}) if number not in opened]
    if current and current[1] < PLAIN and current[0] not in opened:
        closed += [current] * 3
    groups.append(closed)
    added = []
    for group in groups:
        for key in rng.sample(group, min(len(group), 2)):
            added.append((key, data["wait"] + rng.choice([1, 100]), key == current and rng.random() < 0.5))

    # Releases on offer: "A withdrawn release is ruled out, unless its version is equal to `current`".
    others = [key for key in keys if key != current]
    if current:
        others += [key for key in [(current[0], PLAIN, 1), (current[0], FIX, 1), (current[0], FIX, 2)] if key != current]
    for key in rng.sample(others, min(len(others), 3)):
        added.append((key, data["wait"] + 1, True))
    # Releases on offer: "ruled out until more than `wait` days have passed from `released` to `today`".
    waiting = [key for key in keys + ([current] if current else []) if key[1] != FIX]
    for key in rng.sample(waiting, min(len(waiting), 3)):
        added.append((key, rng.choice([data["wait"], data["wait"], 0]), key == current and rng.random() < 0.5))
    rng.shuffle(added)
    return _with_releases(data, added, rng)


def _with_releases(data, added, rng):
    """data with releases (version, age, withdrawn) added under builds that no release has yet, or None if there is no room."""
    added = added[:100 - len(data["releases"])]
    if not added:
        return None
    used = {release["build"] for release in data["releases"]}
    top = min(10_000, max(used, default=1) + 20)
    releases = [dict(release) for release in data["releases"]]
    for key, age, withdrawn in added:
        build = rng.randint(1, top)
        while build in used:
            build = rng.randint(1, 10_000)
        used.add(build)
        releases.insert(rng.randint(0, len(releases)), {"version": _spell(key, rng), "build": build,
                                                        "released": _day(data, age), "withdrawn": withdrawn})
    return {**data, "releases": releases, "limits": [dict(limit) for limit in data["limits"]]}


def _compare_idle(data, output, changed, changed_output):
    if output != changed_output:
        return "releases that are ruled out were added, and the answer changed"
    return None


# Kind 3, items added whose effect the spec states: releases that are on offer if one that is already there is.
def _related(data, rng):
    added = []
    for release in rng.sample(data["releases"], min(len(data["releases"]), 8)):
        key = number, rank, counter = _key(release["version"])
        wanted = [(key, _age(data, release), release["withdrawn"])]
        if rng.random() < 0.6:
            wanted = [((number, FIX, rng.choice([counter, 99])), 0, False)] if rng.random() < 0.5 else [
                ((number, rng.randint(0, 2), rng.choice([1, 2, 99])), data["wait"] + 1, False),
                ((number, PLAIN, 1), data["wait"] + 1, False)]
        for new, age, withdrawn in wanted:
            made = {"version": _spell(new, rng), "released": _day(data, age), "withdrawn": withdrawn}
            if _follows(data, release, made):
                added.append((new, age, withdrawn))
    return _with_releases(data, added, rng)


def _twins(one, two):
    """Equal versions of the same day, both withdrawn or both not: every rule for being on offer treats them alike."""
    return (_key(one["version"]) == _key(two["version"])
            and (one["released"], one["withdrawn"]) == (two["released"], two["withdrawn"]))


def _follows(data, old, new):
    """Whether `new` has to be on offer if `old` is. Both have the same number, so `upto` limits treat them alike."""
    if _twins(old, new):
        return True
    before, after = _key(old["version"]), _key(new["version"])
    number, rank, _ = after
    if before[0] != number or new["withdrawn"] or after in _named(data, "not"):
        return False
    # "Releases with the stage `fix` don't have to wait"; the others are past the wait.
    if rank != FIX and _age(data, new) <= data["wait"]:
        return False
    # "unless one of the `from` limits has an unfinished version with the same number as the release"
    if rank < PLAIN and number not in _opened(data):
        return False
    # `from` and `below` limits with another number treat both alike.
    if after < before and any(key[0] == number and key > after for key in _named(data, "from")):
        return False
    return after < before and before[1] >= PLAIN or not any(key[0] == number for key in _named(data, "below"))


def _split(data, output, changed, changed_output):
    """(added releases, those of them on offer, whether the old ones on offer are as before)"""
    old = {(release["version"], release["build"]) for release in data["releases"]}
    added = [release for release in changed["releases"] if (release["version"], release["build"]) not in old]
    offered = _pairs(changed_output)
    new = [release for release in added if (release["version"], release["build"]) in offered]
    return added, new, [pair for pair in offered if pair in old] == _pairs(output)


def _compare_related(data, output, changed, changed_output):
    # Releases on offer: whether a release is on offer does not depend on other releases.
    added, new, same = _split(data, output, changed, changed_output)
    if not same:
        return "releases were added, and other releases came on offer or went"
    offered = set(_pairs(output))
    for release in added:
        for old in data["releases"]:
            on_offer = (old["version"], old["build"]) in offered
            if on_offer and release not in new and _follows(data, old, release):
                return f"{old['version']} is on offer, so the added {release['version']} has to be too"
            if not on_offer and release in new and _twins(old, release):
                return f"{old['version']} is not on offer, so an equal release of the same day can't be"
    before, after = _pick(output), _pick(changed_output)
    # The pick: a release that was not picked is not picked because of others that join.
    if after != before and after not in {(release["version"], release["build"]) for release in new}:
        return "releases were added, and the pick moved to one that was there before"
    # The pick: "Of releases with equal versions, the one with the highest `build` is picked".
    if before is not None and after == before:
        if any(_key(release["version"]) == _key(before[0]) and release["build"] > before[1] for release in new):
            return "an equal version with a higher build was added, and the pick did not move to it"
    return None


# Kind 3, one item added whose whole effect the spec states: a release that may take over the pick.
def _one_release(data, rng):
    tries = [_joining(data, rng) for _ in range(8)]
    key = next((key for key in tries if _between(data, key)), tries[0])
    return _with_releases(data, [(key, data["wait"] + 1, False)], rng)


def _between(data, key):
    """Whether a version lies between the versions of the limits. Only used to choose which change to make."""
    return (all(key >= other for other in _named(data, "from")) and all(key < other for other in _named(data, "below"))
            and all(key[0][0] <= other[0][0] for other in _named(data, "upto")) and key not in _named(data, "not"))


def _joining(data, rng):
    """A version near those of data."""
    current = _current(data)
    keys = [_key(release["version"]) for release in data["releases"]] + ([current] if current else [])
    if not keys:
        keys = [((1, 0, 0, 0), PLAIN, 1)]
    lines = sorted({key[0][0] for key in keys})
    lines += [line for line in (lines[0] - 1, lines[-1] + 1) if 0 <= line <= 999]
    number, rank, counter = rng.choice(keys)
    way = rng.random()
    if current and way < 0.25:
        key = rng.choice([current, current, (current[0], FIX, 99)])
    elif way < 0.4:
        key = number, rank, counter
    elif way < 0.8:
        key = (rng.choice(lines), *number[1:]), rng.choice([PLAIN, PLAIN, FIX]), 1
    else:
        key = _raise_part(number, rng.randint(1, 3)) or number, rng.choice([PLAIN, FIX]), 1
    return key


def _compare_one_release(data, output, changed, changed_output):
    # Releases on offer: whether a release is on offer does not depend on other releases.
    _, new, same = _split(data, output, changed, changed_output)
    if not same:
        return "a release was added, and other releases came on offer or went"
    before, after, current = _pick(output), _pick(changed_output), _current(data)
    if not new:
        return None if after == before else "the added release is not on offer, and the pick changed"
    added = new[0]["version"], new[0]["build"]
    key = _key(added[0])
    if current is not None and key < current:  # The pick: "whose version is not lower than `current`"
        takes_over = False
    elif before is None:  # Output: "`pick` is `null` if no release takes part"
        takes_over = True
    elif key[0][0] != _key(before[0])[0][0]:  # The pick: the lowest line, or the highest if `current` is `null`
        takes_over = (key[0][0] > _key(before[0])[0][0]) == (current is None)
    else:  # The pick: "the highest version", and of equal ones "the highest `build`"
        takes_over = (key, added[1]) > (_key(before[0]), before[1])
    if after != (added if takes_over else before):
        return f"{added} was added and came on offer, and the pick went from {before} to {after}"
    return None


# Kind 3, one item added whose whole effect the spec states: "A release has to meet all limits", so one more limit takes away
# the releases that don't meet it and leaves the rest.
def _one_limit(data, rng):
    if len(data["limits"]) == 10 or not data["releases"]:
        return None
    keys = [_key(release["version"]) for release in data["releases"]]
    number, rank, counter = rng.choice([key for key in keys if _between(data, key)] or keys)
    kind = rng.choice(["from", "below", "below", "upto", "upto", "not"])
    if kind == "upto":
        version = ".".join(map(str, number[:rng.choice([1, 2, 2, 3, 4])]))
    elif kind == "below" and rng.random() < 0.5:
        version = _spell((number, PLAIN, 1), rng)
    else:
        version = _spell((number, rank, counter), rng)
    limits = [dict(limit) for limit in data["limits"]]
    limits.insert(rng.randint(0, len(limits)), {"kind": kind, "version": version})
    return {**data, "releases": [dict(release) for release in data["releases"]], "limits": limits}


def _compare_one_limit(data, output, changed, changed_output):
    old, new = data["limits"], changed["limits"]
    limit = next(limit for i, limit in enumerate(new) if new[:i] + new[i + 1:] == old)
    kind, key = limit["kind"], _key(limit["version"])
    before, after = _pairs(output), _pairs(changed_output)
    entered = [pair for pair in after if pair not in before]
    # Releases on offer: only a `from` limit with an unfinished version lets releases in, unfinished ones with its number.
    for version, _ in entered:
        if kind != "from" or key[1] >= PLAIN or _key(version)[0] != key[0] or _key(version)[1] >= PLAIN:
            return f"the limit {kind} {limit['version']} was added, and {version} came on offer"
    for pair in before:
        release = _key(pair[0])
        if kind == "from":  # "the release is `V` or higher"
            stays = release >= key
        elif kind == "not":  # "the release is not equal to `V`"
            stays = release != key
        elif kind == "upto":  # "cut to as many parts as are written in `V`, is `V` or lower"
            parts = limit["version"].count(".") + 1
            stays = release[0][:parts] <= key[0][:parts]
        else:  # "lower than `V`. If `V` has no stage, unfinished versions with the same number as `V` don't meet the limit"
            stays = release < key and not (key[1] == PLAIN and release[0] == key[0])
        if stays != (pair in after):
            return f"the limit {kind} {limit['version']} was added, and {pair[0]} {'went' if stays else 'stayed'}"
    return None if entered else _fewer(data, _pick(output), after, _pick(changed_output))


def _fewer(data, before, offered, after):
    """The pick after releases went and none came. The pick: a release that wins among all wins among fewer."""
    if before is None or before in offered:
        return None if after == before else "releases that were not picked went, and the pick changed"
    if after is not None:
        old, new = _key(before[0]), _key(after[0])
        if old[0][0] == new[0][0]:  # "Within that line, the highest version is picked"
            wrong = (new, after[1]) > (old, before[1])
        else:  # the lowest line, or the highest if `current` is `null`
            wrong = (new[0][0] > old[0][0]) == (data["current"] is None)
        if wrong:
            return "the pick went, and the new one should have been picked before"
    return None


# Kind 3, the known effect of another `current`: being on offer depends on it only for withdrawn releases, and the pick is
# made "among the releases on offer whose version is not lower than `current`".
def _other_current(data, rng):
    if not data["releases"]:
        return None
    current = _current(data)
    keys = [_key(release["version"]) for release in data["releases"]]
    keys = [key for key in keys if key != current]
    if current is not None and (not keys or rng.random() < 0.15):
        version = None
    elif keys:
        version = _spell(rng.choice(keys), rng)
    else:
        version = _spell(_key(data["releases"][0]["version"]), rng)
    return {**data, "releases": [dict(release) for release in data["releases"]],
            "limits": [dict(limit) for limit in data["limits"]], "current": version}


def _compare_other_current(data, output, changed, changed_output):
    withdrawn = {(release["version"], release["build"]) for release in data["releases"] if release["withdrawn"]}
    before, after = _pairs(output), _pairs(changed_output)
    if [pair for pair in before if pair not in withdrawn] != [pair for pair in after if pair not in withdrawn]:
        return "current changed, and releases that aren't withdrawn came on offer or went"
    # Releases on offer: "A withdrawn release is ruled out, unless its version is equal to `current`".
    old, new = _current(data), _current(changed)
    if old != new and any(pair in after for pair in before if pair in withdrawn):
        return "current changed, and a withdrawn release stayed on offer"
    first, second = _pick(output), _pick(changed_output)
    if new is None:
        # The pick: the highest line instead of the lowest, with all that took part before still taking part.
        if first in after:
            if second is None or _key(second[0])[0][0] < _key(first[0])[0][0]:
                return "current became null, and the pick went to a lower line"
            if second != first and _key(second[0])[0][0] == _key(first[0])[0][0]:
                return "current became null, and the pick changed within its line"
        return None
    if old is None:
        return None
    if new < old:
        old, new, before, after, first, second = new, old, after, before, second, first
    if set(after) <= set(before):  # a higher `current` only takes releases away
        remaining = [pair for pair in after if _key(pair[0]) >= new]
        return _fewer(data, first, remaining, second)
    return None


COMPARE = {
    "rewritten": _compare_rewritten,
    "idle releases": _compare_idle,
    "related releases": _compare_related,
    "one release": _compare_one_release,
    "one limit": _compare_one_limit,
    "other current": _compare_other_current,
}
