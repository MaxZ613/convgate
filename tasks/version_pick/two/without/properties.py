"""What must hold for every right answer. Kinds: 1 facts, 2 totals, 3 the known effect of a change."""
import re
from datetime import date, timedelta

VERSION = re.compile(r"([\d.]+)(?:-([a-z]+)(\d*))?")
RANK = {"preview": 0, "beta": 1, "rc": 2, None: 3, "fix": 4}
STAGE = {rank: stage for stage, rank in RANK.items()}
PLAIN, FIX = 3, 4
FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)


def _read(text):
    """(four parts, rank of the stage, counter): the order of the section Versions."""
    number, stage, counter = VERSION.fullmatch(text).groups()
    parts = [int(part) for part in number.split(".")]
    return tuple(parts + [0] * (4 - len(parts))), RANK[stage], int(counter or 1)


def _write(rng, version):
    """One of the ways to write a version."""
    number, rank, counter = version
    least = max([1, *(i + 1 for i in range(4) if number[i])])
    text = ".".join(map(str, number[: rng.randint(least, 4)]))
    if rank == PLAIN:
        return text
    return f"{text}-{STAGE[rank]}{'' if counter == 1 and rng.random() < 0.5 else counter}"


def _id(entry):
    """Names a release: equal versions never have the same build."""
    return _read(entry["version"]), entry["build"]


def _entry_problem(entry, known):
    if type(entry) is not dict or set(entry) != {"version", "build"}:
        return "an entry does not have exactly the keys version and build"
    if type(entry["version"]) is not str or type(entry["build"]) is not int:
        return "a version is not a string or a build is not an integer"
    if (entry["version"], entry["build"]) not in known:
        return "an entry is not one of the releases, written as in the input"
    return None


def check(data, output):
    # Kind 1 (shape): "Objects have exactly the keys shown."
    if type(output) is not dict or set(output) != {"offered", "pick"}:
        return "the output does not have exactly the keys offered and pick"
    if type(output["offered"]) is not list:
        return "offered is not a list"
    # Kind 1 (names from the input): "`version` is written as in `releases`."
    known = {(release["version"], release["build"]) for release in data["releases"]}
    pick = output["pick"]
    for entry in output["offered"] + ([] if pick is None else [pick]):
        if problem := _entry_problem(entry, known):
            return problem
    # Kind 1 (order, no repeats): "highest version first. Releases with equal versions are listed by `build`, lowest first."
    offered = [_id(entry) for entry in output["offered"]]
    for (version, build), (after, later) in zip(offered, offered[1:]):
        if version < after or (version == after and build >= later):
            return "offered is not in the stated order, or repeats a release"
    if pick is not None:
        # Kind 1 (names from the output): "The pick is made among the releases on offer".
        if _id(pick) not in offered:
            return "the pick is not on offer"
        # Kind 1 (bound): "whose version is not lower than `current`".
        if data["current"] is not None and _read(pick["version"]) < _read(data["current"]):
            return "the pick is lower than current"
    return None


# ---- changes ----


def changes(data, rng):
    groups = [
        [_nothing_new],
        [_limit_added, _limit_added, _limit_added, _opened],
        [_copies, _fixes, _line_above],
        [_other_current, _other_current, _some_left_out],
        [_same_meaning, _renumbered],
    ]
    rng.shuffle(groups)
    found = []
    for group in groups:
        rng.shuffle(group)
        for make in group:
            changed = make(data, rng)
            if changed is not None:
                found.append((make.__name__[1:], changed))
                break
    return found


def _copy(data, **new):
    copied = {
        "releases": [dict(release) for release in data["releases"]],
        "limits": [dict(limit) for limit in data["limits"]],
        "current": data["current"],
        "today": data["today"],
        "wait": data["wait"],
    }
    return {**copied, **new}


def _shuffled(rng, items):
    return rng.sample(items, len(items))


def _days_ago(data, days):
    """That day, or None if it is before the year 2000."""
    day = date.fromisoformat(data["today"]).toordinal() - days
    return date.fromordinal(day).isoformat() if day >= FIRST.toordinal() else None


def _waited(data, rng):
    """A day for which just more than `wait` days, or some more, have passed."""
    return _days_ago(data, data["wait"] + rng.choice([1, 1, 2, 40])) or _days_ago(data, data["wait"] + 1)


class _Builds:
    """Builds that no release has yet."""

    def __init__(self, data, rng):
        self.used, self.rng = {release["build"] for release in data["releases"]}, rng

    def new(self, near=None):
        while True:
            build = self.rng.randint(1, 10_000)
            if near is not None and self.rng.random() < 0.5:
                build = min(10_000, max(1, near + self.rng.randint(-20, 20)))
            if build not in self.used:
                self.used.add(build)
                return build


def _release(rng, version, build, released, withdrawn=False):
    return {"version": _write(rng, version), "build": build, "released": released, "withdrawn": withdrawn}


def _limit_versions(data, kind):
    return [_read(limit["version"]) for limit in data["limits"] if limit["kind"] == kind]


def _opened_numbers(data):
    return {version[0] for version in _limit_versions(data, "from") if version[1] < PLAIN}


def _some_version(data, rng):
    """A version that occurs in the input or is close to one that does."""
    texts = [release["version"] for release in data["releases"]] * 2 + [limit["version"] for limit in data["limits"]]
    if data["current"] is not None:
        texts += [data["current"]] * (1 + len(texts) // 4)
    number, rank, counter = _read(rng.choice(texts)) if texts else ((1, 0, 0, 0), PLAIN, 1)
    kind = rng.random()
    if kind < 0.2:
        rank, counter = PLAIN, 1
    elif kind < 0.35:
        rank, counter = rng.choice([0, 1, 2, FIX]), rng.choice([1, 2, 10])
    elif kind < 0.5:
        i = rng.randrange(4)
        part = min(999, max(0, number[i] + rng.choice([-1, 1])))
        number = (*number[:i], part, *number[i + 1 :])
    return number, rank, counter


def _nothing_new(data, rng):
    """Releases that a rule keeps from being on offer, and limits that every release meets."""
    builds, current = _Builds(data, rng), None if data["current"] is None else _read(data["current"])
    opened, waited, added = _opened_numbers(data), _waited(data, rng), []

    def add(version, released, withdrawn=False):
        if released is not None:
            added.append(_release(rng, version, builds.new(), released, withdrawn))

    # "A withdrawn release is ruled out, unless its version is equal to `current`."
    for _ in range(2):
        version = _some_version(data, rng)
        if version != current:
            add(version, waited, True)
    # "A release is ruled out until more than `wait` days have passed from `released` to `today`."
    for days in (data["wait"], rng.randint(0, data["wait"])):
        version = _some_version(data, rng)
        if version[1] != FIX:
            add(version, _days_ago(data, days), version == current and rng.random() < 0.5)
    # "An unfinished release is ruled out, unless one of the `from` limits has an unfinished version with the same number"
    numbers = [_some_version(data, rng)[0]]
    numbers += [version[0] for kind in ("below", "not") for version in _limit_versions(data, kind) if version[1] < PLAIN]
    for number in numbers[:3]:
        if number not in opened:
            add((number, rng.choice([0, 1, 2]), rng.choice([1, 2, 10])), waited)
    if current is not None and current[1] < PLAIN and current[0] not in opened:
        add(current, waited, rng.random() < 0.5)
    # "A release has to meet all limits."
    for limit in data["limits"]:
        version = _not_meeting(limit, rng)
        if version is not None:
            add(version, waited, version == current and rng.random() < 0.5)
    room = 100 - len(data["releases"])
    limits = [
        {"kind": "upto", "version": rng.choice(["999", "999.999"])},
        *[dict(limit) for limit in data["limits"][:1]],
    ]
    if all(_read(release["version"])[1] >= PLAIN or any(_read(release["version"])[0])
           for release in data["releases"] + added):
        limits.append({"kind": "from", "version": rng.choice(["0", "0-preview", "0.0-preview1"])})
    limits = _shuffled(rng, limits)[: min(2, 10 - len(data["limits"]))]
    return _copy(data, releases=_shuffled(rng, _copy(data)["releases"] + _shuffled(rng, added)[:room]),
                 limits=_shuffled(rng, _copy(data)["limits"] + limits))


def _not_meeting(limit, rng):
    """A version that doesn't meet the limit, or None."""
    number, rank, counter = _read(limit["version"])
    if limit["kind"] == "not":
        return number, rank, counter
    if limit["kind"] == "below":
        if rank == PLAIN and rng.random() < 0.6:
            return number, rng.choice([0, 1, 2]), rng.choice([1, 2, 10])
        return (number, rank, counter) if rng.random() < 0.6 else (number, FIX, 99)
    if limit["kind"] == "upto":
        last = limit["version"].count(".")
        if number[last] == 999:
            return None
        return (*number[:last], number[last] + 1, *number[last + 1 :]), rng.choice([PLAIN, FIX]), 1
    if counter > 1:
        return number, rank, counter - 1
    if rank == FIX:
        return number, PLAIN, 1
    if rank in (1, 2):
        return number, rank - 1, rng.choice([1, 12])
    last = max((i for i in range(4) if number[i]), default=None)
    return None if last is None else ((*number[:last], number[last] - 1, *number[last + 1 :]), PLAIN, 1)


def _limit_added(data, rng):
    if len(data["limits"]) == 10:
        return None
    version, kind = _some_version(data, rng), rng.choice(["from", "below", "upto", "not"])
    if kind == "below" and version[1] < PLAIN and rng.random() < 0.4:
        version = version[0], PLAIN, 1
    text = _write(rng, version)
    if kind == "upto":
        text = ".".join(map(str, version[0][: rng.choice([1, 2, 2, 3, 4])]))
    limits = _copy(data)["limits"]
    return _copy(data, limits=[*limits, {"kind": kind, "version": text}])  # the added one is the last


def _opened(data, rng):
    """An unfinished release next to a finished one, and a `from` limit for its number."""
    if len(data["limits"]) == 10 or len(data["releases"]) == 100:
        return None
    named = {version[0] for kind in ("from", "below", "not") for version in _limit_versions(data, kind)}
    fitting = [release for release in data["releases"]
               if _read(release["version"])[1] == PLAIN and _read(release["version"])[0] not in named]
    if not fitting:
        return None
    base = rng.choice(fitting)
    number, rank = _read(base["version"])[0], rng.choice([0, 1, 2])
    limit = number, rng.randint(0, rank), 1
    added = _release(rng, (number, rank, rng.choice([1, 2, 10])), _Builds(data, rng).new(), base["released"])
    copied = _copy(data)
    return _copy(data, releases=[*copied["releases"], added],
                 limits=[*copied["limits"], {"kind": "from", "version": _write(rng, limit)}])


def _copies(data, rng):
    """Other builds of some versions, added at the end."""
    count = min(6, len(data["releases"]), 100 - len(data["releases"]))
    if not count:
        return None
    builds, added = _Builds(data, rng), []
    for release in rng.sample(data["releases"], count):
        version, released = _read(release["version"]), release["released"]
        if rng.random() < 0.5:
            released = data["today"] if version[1] == FIX else _days_ago(data, data["wait"] + 1) or released
        added.append(_release(rng, version, builds.new(release["build"]), released, release["withdrawn"]))
    return _copy(data, releases=_copy(data)["releases"] + added)


def _fixes(data, rng):
    """A new fix of today for some versions without a stage, added at the end."""
    named = {version[0] for kind in ("below", "not") for version in _limit_versions(data, kind)}
    present = [_read(release["version"]) for release in data["releases"]]
    plain = sorted({version[0] for version in present if version[1] == PLAIN} - named)
    builds, added = _Builds(data, rng), []
    for number in rng.sample(plain, min(6, len(plain))):
        counter = 1 + max((version[2] for version in present if version[:2] == (number, FIX)), default=0)
        if counter <= 99 and len(present) + len(added) < 100:
            added.append(_release(rng, (number, FIX, counter), builds.new(), data["today"]))
    return _copy(data, releases=_copy(data)["releases"] + added) if added else None


def _line_above(data, rng):
    """A release in a line above all others, added at the end."""
    if len(data["releases"]) == 100 or any(limit["kind"] in ("below", "upto") for limit in data["limits"]):
        return None
    texts = [item["version"] for item in data["releases"] + data["limits"]]
    texts += [] if data["current"] is None else [data["current"]]
    line = max((_read(text)[0][0] for text in texts), default=0) + 1
    released = _days_ago(data, data["wait"] + 1)
    if line > 999 or released is None:
        return None
    version = (line, rng.choice([0, 1]), 0, 0), PLAIN, 1
    return _copy(data, releases=[*_copy(data)["releases"], _release(rng, version, _Builds(data, rng).new(), released)])


def _other_current(data, rng):
    """Another `current`; a release with that version may be withdrawn at the same time."""
    if data["current"] is not None and rng.random() < 0.25:
        return _copy(data, current=None)
    if not data["releases"]:
        return None
    changed = _copy(data)
    chosen = rng.choice(changed["releases"])
    version = _read(chosen["version"])
    if rng.random() < 0.5:
        chosen["withdrawn"] = True
    changed["current"] = _write(rng, version)
    return changed


def _some_left_out(data, rng):
    if not data["releases"]:
        return None
    kept = rng.sample(data["releases"], rng.randint(len(data["releases"]) // 2, len(data["releases"]) - 1))
    return _copy(data, releases=[dict(release) for release in kept])


def _same_meaning(data, rng):
    """Another order, other ways to write the versions, all days moved, and `wait` and `today` raised alike."""
    today = date.fromisoformat(data["today"])
    first = min([today, *(date.fromisoformat(release["released"]) for release in data["releases"])])
    longer = rng.randint(0, min(365 - data["wait"], (LAST - today).days, 40))
    move = timedelta(days=rng.randint(max(-1500, (FIRST - first).days), min(1500, (LAST - today).days - longer)))
    changed = _copy(data, today=(today + move + timedelta(days=longer)).isoformat(), wait=data["wait"] + longer)
    for release in changed["releases"]:
        release["version"] = _write(rng, _read(release["version"]))
        release["released"] = (date.fromisoformat(release["released"]) + move).isoformat()
    for limit in changed["limits"]:
        if limit["kind"] != "upto":
            limit["version"] = _write(rng, _read(limit["version"]))
    if data["current"] is not None:
        changed["current"] = _write(rng, _read(data["current"]))
    rng.shuffle(changed["releases"])
    rng.shuffle(changed["limits"])
    return changed


def _renumbered(data, rng):
    """Other parts, counters and builds in the same order; the releases stay in their places."""
    items = data["releases"] + data["limits"]
    versions = [_read(item["version"]) for item in items] + ([] if data["current"] is None else [_read(data["current"])])
    parts = [_same_order(rng, {version[0][i] for version in versions}, 0, 999) for i in range(4)]
    counters = _same_order(rng, {version[2] for version in versions}, 1, 99)
    builds = _same_order(rng, {release["build"] for release in data["releases"]}, 0, 10_000)

    def renumber(text):
        number, dash, stage = text.partition("-")
        new = ".".join(str(parts[i][int(part)]) for i, part in enumerate(number.split(".")))
        name = stage.rstrip("0123456789")
        return new + dash + name + (str(counters[int(stage[len(name):])]) if stage != name else "")

    changed = _copy(data)
    for item in changed["releases"] + changed["limits"]:
        item["version"] = renumber(item["version"])
    for release in changed["releases"]:
        release["build"] = builds[release["build"]]
    if data["current"] is not None:
        changed["current"] = renumber(data["current"])
    return changed


def _same_order(rng, values, lowest, highest):
    """{old: new} with the same order, in which the lowest value possible stays."""
    old = sorted(values - {lowest})
    tops = [top for top in (12, 120, highest) if lowest + len(old) <= top <= highest]
    new = sorted(rng.sample(range(lowest + 1, rng.choice(tops) + 1), len(old)))
    return {lowest: lowest, **dict(zip(old, new))}


# ---- what the changes must do ----


def compare(name, data, output, changed, changed_output):
    before, after = [_id(entry) for entry in output["offered"]], [_id(entry) for entry in changed_output["offered"]]
    pick = None if output["pick"] is None else _id(output["pick"])
    new_pick = None if changed_output["pick"] is None else _id(changed_output["pick"])
    return COMPARE[name](data, before, pick, changed, after, new_pick)


def _unchanged(data, before, pick, changed, after, new_pick):
    # nothing_new. Kind 3 (items added that have no effect): the rules quoted in _nothing_new; a limit that all releases meet
    # rules none out.
    # same_meaning. Kind 3 (new order, shift): "in no particular order"; "Two versions are equal if neither is lower than the
    # other, however they are written"; only the days "from `released` to `today`" against `wait` matter.
    if after != before:
        return "offered changed, though the change has no effect"
    if new_pick != pick:
        return "the pick changed, though the change has no effect"
    return None


def _compare_renumbered(data, before, pick, changed, after, new_pick):
    # Kind 3 (scale): versions, limits and builds are only compared, so new numbers in the same order change nothing.
    new = {_id(old): _id(now) for old, now in zip(data["releases"], changed["releases"])}
    if after != [new[entry] for entry in before]:
        return "other releases are on offer after a renumbering that keeps the order"
    if new_pick != (None if pick is None else new[pick]):
        return "another release is picked after a renumbering that keeps the order"
    return None


def _compare_some_left_out(data, before, pick, changed, after, new_pick):
    # Kind 3 (items removed): whether a release is on offer doesn't depend on other releases; a pick that is still there stays
    # the highest of the same line.
    kept = {_id(release) for release in changed["releases"]}
    if after != [entry for entry in before if entry in kept]:
        return "leaving out releases changed whether others are on offer"
    if (pick is None or pick in kept) and new_pick != pick:
        return "leaving out releases that were not picked changed the pick"
    return None


def _stays(limit, version):
    number, rank, _ = version
    bound = _read(limit["version"])
    if limit["kind"] == "from":
        return version >= bound
    if limit["kind"] == "not":
        return version != bound
    if limit["kind"] == "upto":
        written = limit["version"].count(".") + 1
        return number[:written] <= bound[0][:written]
    return version < bound and not (bound[1] == PLAIN and rank < PLAIN and number == bound[0])


def _compare_limit_added(data, before, pick, changed, after, new_pick):
    # Kind 3 (an item added whose effect is stated): "A release has to meet all limits", so one more limit takes away what
    # doesn't meet it and nothing else; only a `from` limit with an unfinished version lets in unfinished releases, those with
    # its number. A pick that is still on offer stays the pick if nothing came in.
    limit = changed["limits"][-1]
    number, rank, _ = _read(limit["version"])
    came = [entry for entry in after if entry not in before]
    if [entry for entry in after if entry in before] != [entry for entry in before if _stays(limit, entry[0])]:
        return f"one more limit ({limit['kind']}) did not take away just the releases that don't meet it"
    for version, _ in came:
        if limit["kind"] != "from" or rank >= PLAIN or version[1] >= PLAIN or version[0] != number:
            return "one more limit put a release on offer that it doesn't let in"
        if not _stays(limit, version):
            return "a release came on offer that is lower than the from limit"
    if not came and (pick is None or pick in after) and new_pick != pick:
        return "one more limit changed the pick, though the pick is still on offer"
    return None


def _compare_opened(data, before, pick, changed, after, new_pick):
    # Kind 3 (items added whose effect is stated): "An unfinished release is ruled out, unless one of the `from` limits has an
    # unfinished version with the same number as the release." The added release differs from one without a stage only in
    # the stage, and no other limit names its number.
    limit, added = changed["limits"][-1], _id(changed["releases"][-1])
    number = added[0][0]
    if [entry for entry in after if entry in before] != [entry for entry in before if _stays(limit, entry[0])]:
        return "a from limit did not take away just the releases lower than it"
    if any(version[0] != number or version[1] >= PLAIN for version, build in after if (version, build) not in before):
        return "a from limit with an unfinished version put a release with another number on offer"
    released = changed["releases"][-1]["released"]
    twins = [_id(release) for release in data["releases"]
             if _read(release["version"]) == (number, PLAIN, 1) and release["released"] == released]
    if any(twin in before for twin in twins) and added not in after:
        return "an unfinished release is not on offer, though a from limit has an unfinished version with its number"
    return None


def _compare_copies(data, before, pick, changed, after, new_pick):
    # Kind 3 (items added whose effect is stated): the rules for being on offer don't mention `build`; "Releases with the stage
    # `fix` don't have to wait"; others wait until more than `wait` days have passed. "Of releases with equal versions, the
    # one with the highest `build` is picked."
    old = len(data["releases"])
    added = {_id(release): release for release in changed["releases"][old:]}
    if [entry for entry in after if entry not in added] != before:
        return "another build of a version changed whether other releases are on offer"
    for entry, release in added.items():
        same = [other for other in data["releases"]
                if _read(other["version"]) == entry[0] and other["withdrawn"] == release["withdrawn"]]
        ready = entry[0][1] == FIX or release["released"] == _days_ago(data, data["wait"] + 1)
        if entry not in after and any(
                _id(other) in before and (ready or release["released"] <= other["released"]) for other in same):
            return "another build of a version on offer, which has waited or is a fix, is not on offer"
        if entry in after and any(_id(other) not in before and other["released"] == release["released"] for other in same):
            return "another build of a release that is not on offer is on offer"
    if {version for version, _ in after} == {version for version, _ in before}:
        same = [entry for entry in added if entry in after and pick is not None and entry[0] == pick[0]]
        if new_pick != max([pick, *same] if same else [pick]):
            return "other builds were added, and the pick is not the highest build of the picked version"
    elif new_pick != pick and new_pick not in added:
        return "other builds were added, and another old release is picked"
    return None


def _compare_fixes(data, before, pick, changed, after, new_pick):
    # Kind 3 (items added whose effect is stated): "Releases with the stage `fix` don't have to wait", and a fix is higher than
    # the same number without a stage, so it meets the limits that one meets (none names the number as `below` or `not`).
    # "Within that line, the highest version is picked"; the line is the lowest with a `current`, else the highest.
    added = [_id(release) for release in changed["releases"][len(data["releases"]):]]
    if [entry for entry in after if entry not in added] != before:
        return "a new fix changed whether other releases are on offer"
    numbers = {version[0] for version, _ in before if version[1] == PLAIN}
    if any(entry[0][0] in numbers and entry not in after for entry in added):
        return "a new fix of a version on offer is not on offer"
    if pick is not None:
        higher = [entry for entry in added if entry[0][0] == pick[0][0] and entry in after]
        current = None if data["current"] is None else _read(data["current"])
        joined = [entry for entry in added if entry in after and (
            entry[0][0] not in numbers or current is not None and (entry[0][0], PLAIN, 1) < current <= entry[0])]
        if higher and not joined and new_pick != higher[0]:
            return "a new fix of the picked version is not picked"
        if new_pick != pick and new_pick not in added:
            return "new fixes were added, and another old release is picked"
        line, new_line = pick[0][0][0], new_pick[0][0][0]
        if new_line == line and new_pick[0] < pick[0]:
            return "new fixes were added, and a lower version of the same line is picked"
        if new_line < line if data["current"] is None else new_line > line:
            return "new fixes were added, and the pick moved to the wrong line"
    return None


def _compare_line_above(data, before, pick, changed, after, new_pick):
    # Kind 3 (an item added whose effect is stated): the release meets every limit and has waited. "If `current` is not `null`,
    # the pick comes from the lowest line that has a release taking part. If `current` is `null`, it comes from the highest".
    added = _id(changed["releases"][-1])
    if after != [added, *before]:
        return "a release in a line above all others did not just come first on offer"
    if new_pick != (added if data["current"] is None or pick is None else pick):
        return "a release in a line above all others has the wrong effect on the pick"
    return None


def _compare_other_current(data, before, pick, changed, after, new_pick):
    current = None if changed["current"] is None else _read(changed["current"])
    # Kind 3 (the known effect of another `current`): for being on offer it only matters in "A withdrawn release is ruled out,
    # unless its version is equal to `current`".
    came = [entry for entry in after if entry not in before]
    withdrawn = {_id(release) for release in changed["releases"] if release["withdrawn"]}
    if [entry for entry in after if entry in before] != [e for e in before if e not in withdrawn or e[0] == current]:
        return "another current changed whether a release is on offer that it doesn't matter for"
    was_withdrawn = {_id(release) for release in data["releases"] if release["withdrawn"]}
    if any(entry not in was_withdrawn or entry[0] != current for entry in came):
        return "another current put a release on offer that it doesn't matter for"
    # Kind 3 (the known effect of another `current`): with `null` "all releases on offer take part" and the line is the highest.
    if current is None:
        if after and new_pick is None:
            return "without current nothing is picked, though releases are on offer"
        if pick in after and new_pick[0] < pick[0]:
            return "without current a lower version is picked than with it"
        return None
    # Kind 3 (the known effect of another `current`): releases "not lower than `current`" take part, and the line is the lowest.
    if any(version == current for version, _ in after) and (new_pick is None or new_pick[0][0][0] != current[0][0]):
        return "a release equal to current is on offer, and the pick is not from its line"
    if pick is None or pick not in after or pick[0] < current:
        return None
    if new_pick is None or new_pick[0][0][0] > pick[0][0][0]:
        return "the old pick still takes part, and nothing or a higher line is picked"
    old = None if data["current"] is None else _read(data["current"])
    same_line = pick[0][0][0] == current[0][0]
    if not came and (same_line if old is None else old <= current) and new_pick != pick:
        return "a current that is no higher than the pick changed the pick"
    return None


COMPARE = {
    "nothing_new": _unchanged,
    "same_meaning": _unchanged,
    "renumbered": _compare_renumbered,
    "some_left_out": _compare_some_left_out,
    "limit_added": _compare_limit_added,
    "opened": _compare_opened,
    "copies": _compare_copies,
    "fixes": _compare_fixes,
    "line_above": _compare_line_above,
    "other_current": _compare_other_current,
}
