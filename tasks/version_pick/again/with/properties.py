"""Properties for the hardened grader. Each comment gives the kind (1, 2 or 3 of the brief) and the rule of spec.md."""
from copy import deepcopy
from datetime import date, timedelta

RANKS = ["preview", "beta", "rc", "", "fix"]
PLAIN, FIX = 3, 4
FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)


# ---- versions, dates and small helpers

def _key(text):
    """Four parts, stage, counter: sorts as the section Versions says, and is the same for equal versions."""
    number, _, stage = text.partition("-")
    parts = [int(part) for part in number.split(".")]
    name = stage.rstrip("0123456789")
    return (*parts, *[0] * (4 - len(parts)), RANKS.index(name), int(stage[len(name):] or 1))


def _text(key, rng=None, length=None):
    """The version of a key. With `rng`, any of its spellings; with `length`, that many parts."""
    least = max([1] + [i + 1 for i in range(4) if key[i]])
    if length is None:
        length = rng.randint(least, 4) if rng else least
    text = ".".join(map(str, key[:length]))
    if key[4] == PLAIN:
        return text
    bare = key[5] == 1 and (rng is None or rng.random() < 0.5)
    return f"{text}-{RANKS[key[4]]}{'' if bare else key[5]}"


def _unfinished(key):
    return key[4] < PLAIN


def _of(data, *kinds):
    return [_key(limit["version"]) for limit in data["limits"] if limit["kind"] in kinds]


def _opened(data):
    return {key[:4] for key in _of(data, "from") if _unfinished(key)}


def _current(data):
    return None if data["current"] is None else _key(data["current"])


def _pair(entry):
    return None if entry is None else (_key(entry["version"]), entry["build"])


def _pairs(rows):
    return {_pair(row) for row in rows}


def _ago(data, days):
    """The day so many days before today, or None if it is before 2000."""
    day = date.fromisoformat(data["today"]) - timedelta(days=days)
    return day.isoformat() if day >= FIRST else None


def _age(data, release):
    return (date.fromisoformat(data["today"]) - date.fromisoformat(release["released"])).days


def _add(data, rng, key, released, withdrawn=False):
    """Adds a release at a random place, if there is room and the day exists. Returns its build, or None."""
    if len(data["releases"]) >= 100 or released is None:
        return None
    used = {release["build"] for release in data["releases"]}
    high = min(10000, max(used, default=0) + 20)
    build = rng.choice([b for b in range(1, high + 1) if b not in used] or [b for b in range(1, 10001) if b not in used])
    data["releases"].insert(rng.randint(0, len(data["releases"])), {
        "version": _text(key, rng), "build": build, "released": released, "withdrawn": withdrawn})
    return build


# ---- facts about one output

def check(data, output):
    # Kind 1, Output: exactly these keys, a list of entries, a pick that is an entry or null, whole numbers.
    if type(output) is not dict or set(output) != {"offered", "pick"} or type(output["offered"]) is not list:
        return "not an object with a list offered and a pick"
    pick = output["pick"]
    for entry in output["offered"] + ([] if pick is None else [pick]):
        if type(entry) is not dict or set(entry) != {"version", "build"}:
            return "an entry does not have exactly the keys version and build"
        if type(entry["version"]) is not str or type(entry["build"]) is not int:
            return "an entry has a value of the wrong type"
    # Kind 1, Output: what is offered occurs in the input, written as there, and only once.
    known = {(release["version"], release["build"]) for release in data["releases"]}
    rows = [(entry["version"], entry["build"]) for entry in output["offered"]]
    if not known.issuperset(rows):
        return "a release on offer is not in the input"
    if len(set(rows)) < len(rows):
        return "a release is offered twice"
    # Kind 1, Output: the order of the list, highest version first, equal versions by build, lowest first.
    keys = [_pair(entry) for entry in output["offered"]]
    for (one, first), (two, second) in zip(keys, keys[1:]):
        if one < two:
            return "a higher version is listed after a lower one"
        if one == two and first > second:
            return "equal versions are not listed by build, lowest first"
    if pick is not None:
        # Kind 1, The pick: it is one of the releases on offer.
        if (pick["version"], pick["build"]) not in rows:
            return "the pick is not on offer"
        # Kind 1 (a bound), The pick: not lower than current.
        if data["current"] is not None and _key(pick["version"]) < _key(data["current"]):
            return "the pick is lower than current"
    return None


# ---- changed inputs

def changes(data, rng):
    made = [_rewritten(data, rng), _nothing_new(data, rng)]
    others = [_twins, _fixes, _limit, _limit, _withdraw, _open, _open, _switch, _switch, _line]
    rng.shuffle(others)
    used = set()
    for make in others:
        if len(made) == 4:
            break
        if make not in used and (change := make(data, rng)):
            used.add(make)
            made.append(change)
    return made


def compare(name, data, output, changed, changed_output):
    kind, *words = name.split()
    before, after = _pairs(output["offered"]), _pairs(changed_output["offered"])
    pick, new = _pair(output["pick"]), _pair(changed_output["pick"])
    return COMPARE[kind](words, data, changed, before, after, pick, new)


def _expect(before, after, pick, new, gone=(), come=(), open_to=()):
    """Offered loses `gone` and gains `come`, `open_to` left aside. A pick that stays on offer stays the pick."""
    left = set(open_to)
    if (before - set(gone) | set(come)) - left != after - left:
        return "the change has another effect on the releases on offer than the spec says"
    if pick is not None and pick not in gone and new != pick:
        return "the pick changes, though the change gives no reason for it"
    if pick is None and not come and new is not None:
        return "there is a pick now, though the change gives no reason for it"
    return None


# Kind 3 (a shift, a new order, other spellings), Versions, Limits, Releases on offer: parts that aren't written are 0 and a
# counter that isn't written is 1; only the order of versions counts, so raising all lines, all parts but 0 and all counters
# alike keeps it; days count only by the distance to today, against `wait`; the lists have no order; `below V` is the same
# as `below V-preview`, and `upto 1.4` the same as `below 1.5`. The same releases are on offer, and the same one is picked.
def _rewritten(data, rng):
    out = deepcopy(data)
    texts = [item["version"] for item in out["releases"] + out["limits"]] + ([] if data["current"] is None else [data["current"]])
    keys = [_key(text) for text in texts]
    room = 999 - max((max(key[:4]) for key in keys), default=0)
    more = 99 - max((key[5] for key in keys), default=1)
    up = min(room, rng.choice([0, 1, 5, 8, 9, 90, 98, 500, room, rng.randint(0, room)]))
    count = min(more, rng.choice([0, 1, 7, 8, 9, more]))
    for release in out["releases"]:
        release["version"] = _text(_raised(_key(release["version"]), up, count), rng)
    for limit in out["limits"]:
        key = _raised(_key(limit["version"]), up, count)
        if limit["kind"] == "upto":
            length = limit["version"].count(".") + 1
            limit["version"] = _text(key, length=length)
            if key[length - 1] < 999 and rng.random() < 0.4:
                raised = (*key[:length - 1], key[length - 1] + 1, *[0] * (4 - length), PLAIN, 1)
                limit.update(kind="below", version=_text(raised, rng))
        else:
            if limit["kind"] == "below" and key[4] == PLAIN and rng.random() < 0.6:
                key = (*key[:4], 0, 1)
            limit["version"] = _text(key, rng)
    if out["current"] is not None:
        out["current"] = _text(_raised(_key(out["current"]), up, count), rng)

    today = date.fromisoformat(data["today"])
    days = [date.fromisoformat(release["released"]) for release in data["releases"]]
    first = min(days, default=today)
    shift = rng.randint((FIRST - first).days, (LAST - today).days)
    if rng.random() < 0.5:
        shift = max((FIRST - first).days, min((LAST - today).days, rng.randint(-200, 200)))
    longer = rng.randint(0, min(365 - data["wait"], (first - FIRST).days + shift, 40))
    out["today"] = (today + timedelta(days=shift)).isoformat()
    out["wait"] += longer
    for release, day in zip(out["releases"], days):
        release["released"] = (day + timedelta(days=shift - longer)).isoformat()
    rng.shuffle(out["releases"])
    rng.shuffle(out["limits"])
    return f"rewritten {up} {count}", out


def _raised(key, up, count):
    line, *parts = key[:4]
    counter = key[5] if key[4] == PLAIN else key[5] + count
    return (line + up, *(part and part + up for part in parts), key[4], counter)


def _same_rewritten(words, data, changed, before, after, pick, new):
    up, count = map(int, words)
    before = {(_raised(key, up, count), build) for key, build in before}
    return _expect(before, after, pick and (_raised(pick[0], up, count), pick[1]), new)


# Kind 3 (items added that must have no effect), Limits and Releases on offer: releases that one rule shuts out; limits that
# a stricter one of the same kind covers or that no release fails; days moved without crossing `wait`, any day for a `fix`.
def _nothing_new(data, rng):
    out = deepcopy(data)
    _move_days(out, rng)
    shut = _shut_out(data, rng)
    rng.shuffle(shut)
    for key, released, withdrawn in shut[:12]:
        _add(out, rng, key, released, withdrawn)
    loose = _loose_limits(out, rng)
    rng.shuffle(loose)
    for limit in loose[:min(3, 10 - len(out["limits"]))]:
        out["limits"].insert(rng.randint(0, len(out["limits"])), limit)
    return "nothing", out


def _move_days(out, rng):
    for release in out["releases"]:
        if _key(release["version"])[4] == FIX:
            day = _ago(out, rng.choice([0, out["wait"], rng.randint(0, 400)]))
        else:
            day = _ago(out, out["wait"] + (1 if _age(out, release) > out["wait"] else 0))
        if day and rng.random() < 0.8:
            release["released"] = day


def _shut_out(data, rng):
    """(version, day, withdrawn) of releases that can't be on offer."""
    old, young = _ago(data, data["wait"] + 1), _ago(data, data["wait"])
    current, opened = _current(data), _opened(data)
    keys = [_key(release["version"]) for release in data["releases"]]
    shut = []
    for key in rng.sample(keys, min(3, len(keys))):
        if key != current:
            shut.append((key, old, True))
    settled = [key for key in keys if key[4] != FIX]
    for key in rng.sample(settled, min(3, len(settled))):
        shut.append((key, young, False))
    unfinished = rng.choice([0, 1, 2]), rng.choice([1, 2, 5])
    named = _of(data, "from", "below", "not") + ([current] if current else [])
    for key in rng.sample(keys, min(3, len(keys))) + rng.sample(named, min(3, len(named))):
        if key[:4] not in opened:
            shut.append(((*key[:4], *unfinished), old, False))
    for limit in data["limits"]:
        key = _key(limit["version"])
        if limit["kind"] == "not":
            shut.append((key, old, False))
        elif limit["kind"] == "below":
            shut.append((key, old, False))
            if key[4] == PLAIN:
                shut.append(((*key[:4], *unfinished), old, False))
        elif limit["kind"] == "upto":
            last = limit["version"].count(".")
            if key[last] < 999:
                shut.append(((*key[:last], key[last] + 1, *[0] * (3 - last), rng.choice([PLAIN, FIX]), 1), old, False))
        elif key[5] > 1:
            shut.append(((*key[:5], key[5] - 1), old, False))
        elif key[4] in (1, 2, FIX):
            shut.append(((*key[:4], key[4] - 1, 1), old, False))
    return shut


def _loose_limits(data, rng):
    """Limits that shut nothing out, and let nothing in, beyond what the others do."""
    keys = [_key(release["version"]) for release in data["releases"]]
    loose = [dict(limit) for limit in data["limits"][:1]]
    lowest = max(_of(data, "from"), default=None)
    if lowest:
        lower = [key for key in keys + _of(data, "from", "not") if key[:4] < lowest[:4]]
        if lowest[0]:
            lower.append((lowest[0] - 1, *lowest[1:4], rng.choice([1, 2, PLAIN]), 1))
        if lower:
            loose.append({"kind": "from", "version": _text(rng.choice(lower), rng)})
    elif not any(key[:4] == (0, 0, 0, 0) for key in keys):
        loose.append({"kind": "from", "version": "0"})
    highest = min(_of(data, "below"), default=None)
    if highest is None:
        if max(keys, default=(0,)) < (999, 999, 999, 999, FIX, 99):
            loose.append({"kind": "below", "version": "999.999.999.999-fix99"})
    elif highest[0] < 999:
        loose.append({"kind": "below", "version": _text((highest[0] + 1, *highest[1:4], rng.choice([1, PLAIN, FIX]), 1), rng)})
    top = min(_of(data, "upto"), default=None)
    if top is None:
        loose.append({"kind": "upto", "version": "999"})
    elif top[0] < 999:
        loose.append({"kind": "upto", "version": str(top[0] + 1)})
    for key in rng.sample(keys, min(2, len(keys))):
        near = (*key[:4], rng.randrange(5), 1)
        if near not in keys:
            loose.append({"kind": "not", "version": _text(near, rng)})
    return loose


def _same_nothing(words, data, changed, before, after, pick, new):
    return _expect(before, after, pick, new)


# Kind 3 (items added), Releases on offer and The pick: a second release that differs only in build, and in how its version
# is written, is on offer if the first is. Of equal versions the one with the highest build is picked.
def _twins(data, rng):
    out, words, seen = deepcopy(data), [], set()
    for i in rng.sample(range(len(data["releases"])), min(6, len(data["releases"]))):
        release = data["releases"][i]
        key = _key(release["version"])
        if key not in seen and (build := _add(out, rng, key, release["released"], release["withdrawn"])):
            seen.add(key)
            words.append(f"{i}:{build}")
    return (" ".join(["twins", *words]), out) if words else None


def _same_twins(words, data, changed, before, after, pick, new):
    come = set()
    for word in words:
        i, build = map(int, word.split(":"))
        key, own = _pair(data["releases"][i])
        if (key, own) in before:
            come.add((key, build))
            if pick and pick[0] == key and build > pick[1]:
                pick = key, build
    if before | come != after:
        return "a release and its twin are not treated alike"
    return None if new == pick else "a twin changes the pick in a way the spec does not give"


# Kind 3 (items added), Versions, Releases on offer and The pick: `V-fix` comes right after `V` and doesn't have to wait, so if
# `V` is on offer, a `V-fix` of today is too, and it is picked in place of `V`. Left out where a limit or current lies between.
def _fixes(data, rng):
    out, words = deepcopy(data), []
    between = {key[:4] for key in _of(data, "below", "not") if key[4] == FIX}
    if data["current"] is not None and _current(data)[4] == FIX:
        between.add(_current(data)[:4])
    keys = {_key(release["version"]) for release in data["releases"]}
    plain = sorted(key for key in keys if key[4] == PLAIN and key[:4] not in between and (*key[:4], FIX, 1) not in keys)
    for key in rng.sample(plain, min(3, len(plain))):
        if build := _add(out, rng, (*key[:4], FIX, 1), data["today"]):
            words.append(f"{_text(key)}:{build}")
    return (" ".join(["fixes", *words]), out) if words else None


def _same_fixes(words, data, changed, before, after, pick, new):
    come, unclear = set(), set()
    offered = {key for key, _ in before}
    for word in words:
        text, build = word.split(":")
        key = _key(text)
        fix = (*key[:4], FIX, 1), int(build)
        (come if key in offered else unclear).add(fix)
        if pick and pick[0] == key:
            pick = fix
    if (before | come) != after - unclear:
        return "a fix of a release on offer is not on offer, or changes the others"
    if not unclear & after and new != pick:
        return "a fix changes the pick in a way the spec does not give"
    return None


# Kind 3 (an item added whose whole effect the spec states), Limits: one more limit takes away the releases that don't meet it
# and no others. A `from` with an unfinished version is added only where its number has such a limit already.
def _limit(data, rng):
    keys = [_key(release["version"]) for release in data["releases"]]
    if not keys or len(data["limits"]) >= 10:
        return None
    opened = _opened(data)
    kind = rng.choice(["from", "below", "below", "upto", "not"])
    key, length = rng.choice(keys), None
    if kind == "from" and _unfinished(key) and key[:4] not in opened:
        key = (*key[:4], PLAIN, 1)
    if kind == "below":
        inside = [key for key in keys if _unfinished(key) and key[:4] in opened]
        if inside and rng.random() < 0.6:
            key = max(inside)
            key = (*key[:4], *rng.choice([key[4:], (2, 99), (FIX, 1)]))
    if kind == "upto":
        key, length = (*key[:4], PLAIN, 1), rng.randint(1, 4)
    out = deepcopy(data)
    text = _text(key, rng, length)
    out["limits"].insert(rng.randint(0, len(out["limits"])), {"kind": kind, "version": text})
    return f"limit {kind} {text}", out


def _same_limit(words, data, changed, before, after, pick, new):
    kind, text = words
    bound, length = _key(text), text.count(".") + 1
    if kind == "from":
        gone = {pair for pair in before if pair[0] < bound}
    elif kind == "not":
        gone = {pair for pair in before if pair[0] == bound}
    elif kind == "upto":
        gone = {pair for pair in before if pair[0][:length] > bound[:length]}
    else:
        first = (*bound[:4], 0, 1) if bound[4] == PLAIN else bound
        gone = {pair for pair in before if pair[0] >= first}
    return _expect(before, after, pick, new, gone)


# Kind 3 (a change whose whole effect the spec states), Releases on offer: releases that are now withdrawn are no longer on
# offer, but those with a version equal to current stay.
def _withdraw(data, rng):
    if not data["releases"]:
        return None
    out, current = deepcopy(data), _current(data)
    for release in out["releases"]:
        if _key(release["version"]) == current or rng.random() < 0.3:
            release["withdrawn"] = True
    return "withdraw", out


def _same_withdraw(words, data, changed, before, after, pick, new):
    current = _current(data)
    gone = {_pair(release) for release in changed["releases"] if release["withdrawn"] and _key(release["version"]) != current}
    return _expect(before, after, pick, new, gone)


# Kind 3 (items added), Limits and Releases on offer: with `from N-preview` and `below N-fix` added, what lies outside goes, and
# unfinished versions of the number N may be on offer. If `N` is on offer, so is an added unfinished one that has waited:
# it meets every limit that `N` meets. It is lower than `N`, so it takes no pick from it.
def _open(data, rng):
    old = _ago(data, data["wait"] + 1)
    froms, banned = [key[:4] for key in _of(data, "from")], _of(data, "not")
    plain = sorted({key for key in (_key(release["version"]) for release in data["releases"])
                    if key[4] == PLAIN and all(number < key[:4] for number in froms)})
    if not plain or not old or len(data["limits"]) > 8:
        return None
    fit = [key for key in plain if key not in banned] or plain
    number = rng.choice(fit)[:4]
    added = rng.choice([key for stage in (0, 1, 2) for count in (1, 2, 3, 10, 12)
                        if (key := (*number, stage, count)) not in banned])
    out = deepcopy(data)
    build = _add(out, rng, added, old)
    if build is None:
        return None
    limits = [{"kind": "from", "version": _text((*number, 0, 1), rng)}]
    if rng.random() < 0.6:
        limits.append({"kind": "below", "version": _text((*number, FIX, 1), rng)})
    for limit in limits:
        out["limits"].insert(rng.randint(0, len(out["limits"])), limit)
    return f"open {_text(added)} {build} {len(limits)}", out


def _same_open(words, data, changed, before, after, pick, new):
    added, build, limits = _key(words[0]), int(words[1]), int(words[2])
    number = added[:4]
    gone = {pair for pair in before if pair[0] < (*number, 0, 1) or limits == 2 and pair[0] >= (*number, FIX, 1)}
    early = {pair for pair in after if pair[0][:4] == number and _unfinished(pair[0])}
    if before - gone != after - early:
        return "opening a number changes other releases on offer than the spec says"
    if any(key == (*number, PLAIN, 1) for key, _ in before):
        if (added, build) not in after:
            return "an unfinished release is not on offer, though a from limit opens its number"
        if pick and pick not in gone and new != pick:
            return "a lower version of the same number takes the pick"
    return None


# Kind 3 (another current), Releases on offer and The pick: current decides only whether withdrawn releases equal to it are on
# offer, and who takes part. If a release on offer becomes current, it takes part and no lower line does, so the pick is from
# its line. A pick stays if current rises within its line and not above it. Without current, no pick gets lower.
def _switch(data, rng):
    keys = sorted({_key(release["version"]) for release in data["releases"]} - {_current(data)})
    if not keys:
        return None
    out = deepcopy(data)
    out["current"] = None if data["current"] is not None and rng.random() < 0.2 else _text(rng.choice(keys), rng)
    return "switch", out


def _same_switch(words, data, changed, before, after, pick, new):
    was, now = _current(data), _current(changed)
    unclear = {_pair(release) for release in data["releases"]
               if release["withdrawn"] and _key(release["version"]) in (was, now)}
    if before - unclear != after - unclear:
        return "another current changes more than the withdrawn releases equal to it"
    if now is None:
        if pick and pick not in unclear and (new is None or new[0] < pick[0]):
            return "without current, the pick is lower"
        return None
    if any(key == now for key, _ in before) and (new is None or new[0][0] != now[0]):
        return "current is on offer, but the pick is not from its line"
    if pick and now[0] == pick[0][0] and now < pick[0] and (was is None or was < now) and new != pick:
        return "a current below the pick, in its line, changes the pick"
    return None


# Kind 3 (an item added), The pick: a finished release that has waited, in a line above all others and inside all limits, is on
# offer. Without current the highest line is picked from; with current the lowest, so a pick there was stays.
def _line(data, rng):
    old = _ago(data, data["wait"] + 1)
    keys = [_key(release["version"]) for release in data["releases"]]
    line = 1 + max([key[0] for key in keys + _of(data, "from", "not")] + [(_current(data) or (0,))[0]])
    if line > 999 or any(key[0] <= line for key in _of(data, "below", "upto")):
        return None
    key = (line, *rng.choice(keys or [(0, 0, 0, 0)])[1:4], PLAIN, 1)
    out = deepcopy(data)
    build = _add(out, rng, key, old)
    return build and (f"line {_text(key)} {build}", out)


def _same_line(words, data, changed, before, after, pick, new):
    added = _key(words[0]), int(words[1])
    if before | {added} != after:
        return "a release in a new line is not on offer, or changes the others"
    if data["current"] is None or pick is None:
        pick = added
    return None if new == pick else "a release in a new highest line changes the pick in a way the spec does not give"


COMPARE = {"rewritten": _same_rewritten, "nothing": _same_nothing, "twins": _same_twins, "fixes": _same_fixes, "limit": _same_limit,
           "withdraw": _same_withdraw, "open": _same_open, "switch": _same_switch, "line": _same_line}
