"""What must hold for any right pick. No property goes through the limits and rules for the releases of `data`."""
import copy
from datetime import date, timedelta

RANK = {"preview": 0, "beta": 1, "rc": 2, "": 3, "fix": 4}


def key(text):
    """Sorts versions as "Versions" in the spec orders them. Used for order, equality and for building inputs."""
    number, _, stage = text.partition("-")
    parts = [int(part) for part in number.split(".")]
    name = stage.rstrip("0123456789")
    return tuple(parts + [0] * (4 - len(parts))), RANK[name], int(stage[len(name):] or 1)


def unfinished(version):
    return key(version)[1] < 3


def check(data, output):
    # Kind 1, shape.
    if set(output) != {"offered", "pick"}:
        return "the output does not have exactly the keys offered and pick"
    offered, pick = output["offered"], output["pick"]
    if any(set(entry) != {"version", "build"} or type(entry["build"]) is not int for entry in offered):
        return "an entry of offered does not have the right form"
    # Kind 1, names: what is offered and picked occurs in the input, written the same way, and once.
    known = {(release["version"], release["build"]) for release in data["releases"]}
    listed = [(entry["version"], entry["build"]) for entry in offered]
    if len(set(listed)) < len(listed) or not set(listed) <= known:
        return "offered has a release twice or one that does not exist"
    if pick is not None and pick not in offered:
        return "the pick is not on offer"
    # Kind 1, order: "highest version first. Releases with equal versions are listed by `build`, lowest first".
    for one, two in zip(offered, offered[1:]):
        if key(one["version"]) < key(two["version"]):
            return "a lower version comes before a higher one"
        if key(one["version"]) == key(two["version"]) and one["build"] > two["build"]:
            return "equal versions are not listed by build, lowest first"
    # Kind 1, bound: the pick is "not lower than `current`".
    if pick and data["current"] and key(pick["version"]) < key(data["current"]):
        return "the pick is lower than current"
    # Kind 1: without `current` all releases on offer take part, so there is a pick if there is one.
    if offered and data["current"] is None and pick is None:
        return "nothing is picked though releases are on offer"
    return None


def changes(data, rng):
    made = []
    if len(data["limits"]) < 10 and data["releases"]:
        made.append(new_limit(data, rng))
    if len(data["releases"]) <= 80:
        made.append(ruled_out(data, rng))
        if rng.random() < 0.6:
            made.append(rng.choice([twins, one_more])(data, rng))
            return made
    made.append(("no effect", no_effect(data, rng)))
    return made


def respelled(rng, text):
    """An equal version, perhaps written in another way."""
    number, dash, stage = text.partition("-")
    parts = number.split(".")
    while len(parts) > 1 and parts[-1] == "0":
        parts.pop()
    parts += ["0"] * rng.randrange(0, 5 - len(parts))
    name = stage.rstrip("0123456789")
    count = stage[len(name):] or "1"
    if dash and count == "1":
        count = rng.choice(["", "1"])
    return ".".join(parts) + (f"-{name}{count}" if dash else "")


def age(data, release):
    return (date.fromisoformat(data["today"]) - date.fromisoformat(release["released"])).days


def day(data, days):
    """The day so many days before today, or None if the spec has no such day."""
    text = (date.fromisoformat(data["today"]) - timedelta(days=days)).isoformat()
    return text if text >= "2000-01-01" else None


def no_effect(data, rng):
    """Versions written in another way, other orders, other ages on the same side of `wait`, limits that every release meets."""
    new = copy.deepcopy(data)
    current = key(data["current"]) if data["current"] else None
    for release in new["releases"]:
        old, fix = age(data, release), "fix" in release["version"]
        if fix:
            other = rng.choice([0, data["wait"], old])
        elif old > data["wait"]:
            other = rng.choice([data["wait"] + 1, old, old + 50])
        else:
            other = rng.choice([data["wait"], data["wait"], 0])
        release["released"] = day(data, other) or release["released"]
        if key(release["version"]) == current:
            release["withdrawn"] = rng.random() < 0.5
        release["version"] = respelled(rng, release["version"])
    for limit in new["limits"]:
        if limit["kind"] != "upto":
            limit["version"] = respelled(rng, limit["version"])
    if current:
        new["current"] = respelled(rng, data["current"])
    keys = [key(release["version"]) for release in data["releases"]]
    more = [{"kind": "below", "version": "999.999.999.999-fix99"}, {"kind": "upto", "version": "999"},
            {"kind": "not", "version": "998.7"}]
    if all(k[0] != (0, 0, 0, 0) for k in keys):
        more.append({"kind": "from", "version": "0-preview"})  # lets in unfinished versions of the number 0 only
    if keys:
        more.append({"kind": "upto", "version": str(max(k[0][0] for k in keys))})  # parts cut off don't matter
    if any(k[0][0] >= 998 for k in keys):
        more = []
    rng.shuffle(more)
    new["limits"] += more[:10 - len(new["limits"])]
    rng.shuffle(new["limits"])
    rng.shuffle(new["releases"])
    return new


def builder(new, rng):
    """Adds a release whose version and build don't occur yet."""
    taken = {(key(release["version"]), release["build"]) for release in new["releases"]}

    def add(version, released, withdrawn=False, build=None):
        build = build or rng.choice([n for n in rng.sample(range(1, 10001), 200) if (key(version), n) not in taken])
        if released is None or (key(version), build) in taken:
            return False
        taken.add((key(version), build))
        new["releases"].insert(rng.randrange(len(new["releases"]) + 1),
                               {"version": version, "build": build, "released": released, "withdrawn": withdrawn})
        return True

    return add


def ruled_out(data, rng):
    """Releases added of which each one breaks one rule, most of them otherwise like a release that is there."""
    new = copy.deepcopy(data)
    add, wait = builder(new, rng), data["wait"]
    old = day(data, wait + 1) or day(data, wait)
    current = key(data["current"]) if data["current"] else None
    versions = [release["version"] for release in data["releases"]]
    for version in rng.sample(versions, min(6, len(versions))):
        if "fix" not in version:  # "until more than `wait` days have passed"
            add(respelled(rng, version), day(data, wait))
        if key(version) != current:  # withdrawn
            add(respelled(rng, version), old, withdrawn=True)
    opened = {key(limit["version"])[0] for limit in data["limits"] if limit["kind"] == "from" and unfinished(limit["version"])}
    for number in {version.partition("-")[0] for version in versions}:
        if key(number)[0] not in opened:  # unfinished, and no `from` limit has an unfinished version with this number
            add(f"{number}-{rng.choice(['preview', 'beta3', 'rc12', 'rc'])}", old)
    for limit in data["limits"]:
        version, kind = limit["version"], limit["kind"]
        number, _, _ = version.partition("-")
        if kind == "not":
            add(respelled(rng, version), old)
        elif kind == "below":
            add(respelled(rng, version), old)
            add(f"{number}-fix7" if key(version) < key(f"{number}-fix7") else version, old)
            if "-" not in version:  # "unfinished versions with the same number as `V` don't meet the limit either"
                for stage in "preview", "beta2", "rc3":
                    add(f"{number}-{stage}", old)
        elif kind == "from":
            if key(version) > key(f"{number}-preview"):
                add(f"{number}-preview", old)
            if key(version) > key(f"{number}-rc"):
                add(f"{number}-rc", old)
            if key(version) > key(number):
                add(number, old)
        else:
            *front, last = number.split(".")
            if int(last) < 999:  # one more in the last part that is written
                higher = ".".join([*front, str(int(last) + 1)])
                add(higher, old)
                add(f"{higher}-fix", old)
    new["releases"] = new["releases"][:100] if len(new["releases"]) <= 100 else data["releases"]
    return "ruled out", new


def twins(data, rng):
    """For some releases a second one of an equal version, as old and withdrawn or not alike, with the build one higher."""
    new = copy.deepcopy(data)
    add = builder(new, rng)
    for release in rng.sample(data["releases"], min(12, len(data["releases"]))):
        if release["build"] < 10000:
            add(respelled(rng, release["version"]), release["released"], release["withdrawn"], release["build"] + 1)
    return "twins", new


def one_more(data, rng):
    """One release added near the others, old enough and not withdrawn. Whether it is on offer is up to the limits."""
    new = copy.deepcopy(data)
    near = rng.choice([release["version"] for release in data["releases"]] or ["1.2"])
    parts = near.partition("-")[0].split(".")
    i = rng.randrange(len(parts))
    i = rng.choice([0, i])
    parts[i] = str(min(900, max(0, int(parts[i]) + rng.choice([-1, 1, 1, 8]))))
    version = rng.choice([".".join(parts), ".".join(parts), ".".join(parts[:i + 1]), near.partition("-")[0]])
    version += rng.choice(["", "", "-fix", "-fix3"])
    builder(new, rng)(version, day(data, data["wait"] + 1))
    return "one more", new


def new_limit(data, rng):
    """One limit more, at or next to a version that is there."""
    new = copy.deepcopy(data)
    opened = {key(limit["version"])[0] for limit in data["limits"] if limit["kind"] == "from" and unfinished(limit["version"])}
    versions = [release["version"] for release in data["releases"]]
    likely = [v for v in versions if unfinished(v) and key(v)[0] in opened]
    if likely and rng.random() < 0.75:  # an end just above unfinished versions that may be on offer
        number = rng.choice(likely).partition("-")[0]
        version = number + rng.choice(["", "-rc12", "-rc12", "-fix"])
        new["limits"].insert(rng.randrange(len(new["limits"]) + 1), {"kind": "below", "version": version})
        return f"new limit below {version}", new
    version = respelled(rng, rng.choice(versions))
    number = version.partition("-")[0]
    kind = rng.choice(["from", "below", "below", "below", "upto", "not"])
    if kind == "upto":
        version = ".".join(number.split(".")[:rng.choice([1, 2, 2, 3, 4])])
    elif kind == "from":
        version = version if not unfinished(version) else number
    elif kind == "below":
        version = rng.choice([version, number, f"{number}-rc12", f"{number}-fix"])
    new["limits"].insert(rng.randrange(len(new["limits"]) + 1), {"kind": kind, "version": version})
    return f"new limit {kind} {version}", new


def compare(name, data, output, changed, changed_output):
    def plain(entry):
        return entry and (key(entry["version"]), entry["build"])

    old, now = [plain(e) for e in output["offered"]], [plain(e) for e in changed_output["offered"]]
    pick, new_pick = plain(output["pick"]), plain(changed_output["pick"])
    added = {(key(r["version"]), r["build"]) for r in changed["releases"]} - {
        (key(r["version"]), r["build"]) for r in data["releases"]}

    # Kind 3, no effect: versions are equal "however they are written", lists are "in no particular order", an age counts only as
    # more than `wait` or not and not at all for `fix`, `withdrawn` says nothing for `current`, and an added limit that every
    # release meets rules nothing out.
    if name == "no effect":
        return None if (old, pick) == (now, new_pick) else "the answer changes though nothing that counts has changed"

    # Kind 3, items added without effect: each breaks one rule of "Limits" or "Releases on offer" by itself.
    if name == "ruled out":
        return None if output == changed_output else "releases that one rule shuts out change the answer"

    # Kind 3, items added: a release that differs from another one only in a build one higher is on offer with it, and is
    # picked in its place ("the one with the highest `build`").
    if name == "twins":
        if set(now) - added != set(old):
            return "added releases change whether others are on offer"
        for version, build in added:
            if ((version, build) in now) != ((version, build - 1) in now):
                return "of two releases alike but for the build only one is on offer"
        if (pick is None) != (new_pick is None):
            return "twins change whether there is a pick"
        if pick and (new_pick[0] != pick[0] or new_pick[1] < pick[1] or (pick[0], pick[1] + 1) in now and new_pick == pick):
            return "of equal versions not the highest build is picked"
        return None

    # Kind 3, one item added: the others stay on offer or not. If it is on offer and takes part, it is picked instead of the old
    # pick just if its line comes first (lowest with `current`, highest without) or, in the same line, it is higher.
    if name == "one more":
        if [entry for entry in now if entry not in added] != old:
            return "an added release changes whether others are on offer"
        joined = [entry for entry in now if entry in added]
        if not joined or data["current"] and joined[0][0] < key(data["current"]):
            return None if new_pick == pick else "a release that does not take part changes the pick"
        if pick is None:
            return None if new_pick == joined[0] else "the only release that takes part is not picked"
        line, other = pick[0][0][0], joined[0][0][0][0]
        better = joined[0] > pick if line == other else (other < line) == (data["current"] is not None)
        return None if new_pick == (joined[0] if better else pick) else "an added release changes the pick wrongly"

    # Kind 3, a limit added: "A release has to meet all limits", so those on offer stay but for the ones that don't meet the new
    # one, by the one sentence for its kind. (A new `from` limit is a finished version, so it opens nothing.) If the pick stays on
    # offer it stays the pick, as it was chosen among more.
    kind, limit = name.removeprefix("new limit ").split(" ")
    v, written = key(limit), limit.count(".") + 1

    def meets(version):
        if kind == "from":
            return version >= v
        if kind == "not":
            return version != v
        if kind == "upto":
            return version[0][:written] <= v[0][:written]
        return version < v and not ("-" not in limit and version[1] < 3 and version[0] == v[0])

    if now != [entry for entry in old if meets(entry[0])]:
        return "a new limit does not take away just the releases that don't meet it"
    if pick in now and new_pick != pick:
        return "a new limit changes the pick though the old one is still on offer"
    return None
