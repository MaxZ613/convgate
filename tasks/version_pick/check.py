"""The reference answer, and the check the graders use. Every input has exactly one answer."""
from datetime import date

STAGES = {"preview": 0, "beta": 1, "rc": 2, "": 3, "fix": 4}
UNFINISHED = 3  # stages below this one


def _key(version):
    """(number as four parts, stage, counter), which sorts as the spec orders versions."""
    number, _, stage = version.partition("-")
    parts = [int(part) for part in number.split(".")]
    name = stage.rstrip("0123456789")
    return tuple(parts + [0] * (4 - len(parts))), STAGES[name], int(stage[len(name):] or 1)


def _meets(key, limit):
    bound = _key(limit["version"])
    if limit["kind"] == "from":
        return key >= bound
    if limit["kind"] == "below":
        early = bound[1] == STAGES[""] and key[0] == bound[0] and key[1] < UNFINISHED
        return key < bound and not early
    if limit["kind"] == "upto":
        length = limit["version"].count(".") + 1
        return key[0][:length] <= bound[0][:length]
    return key != bound


def _on_offer(release, data, current, opened):
    key = _key(release["version"])
    if not all(_meets(key, limit) for limit in data["limits"]):
        return False
    if key[1] < UNFINISHED and key[0] not in opened:
        return False
    if release["withdrawn"] and key != current:
        return False
    age = (date.fromisoformat(data["today"]) - date.fromisoformat(release["released"])).days
    return age > data["wait"] or key[1] == STAGES["fix"]


def _entry(release):
    return {"version": release["version"], "build": release["build"]}


def reference(data):
    current = None if data["current"] is None else _key(data["current"])
    froms = [_key(limit["version"]) for limit in data["limits"] if limit["kind"] == "from"]
    opened = {key[0] for key in froms if key[1] < UNFINISHED}
    offered = [release for release in data["releases"] if _on_offer(release, data, current, opened)]
    offered.sort(key=lambda release: release["build"])
    offered.sort(key=lambda release: _key(release["version"]), reverse=True)

    taking_part = [release for release in offered if current is None or _key(release["version"]) >= current]
    pick = None
    if taking_part:
        lines = [_key(release["version"])[0][0] for release in taking_part]
        line = max(lines) if current is None else min(lines)
        inside = [release for release, own in zip(taking_part, lines) if own == line]
        pick = _entry(max(inside, key=lambda release: (_key(release["version"]), release["build"])))
    return {"offered": [_entry(release) for release in offered], "pick": pick}


def _same(got, want):
    """Is `got` the entry `want`, with the right types?"""
    if type(got) is not dict or got.keys() != want.keys():
        return False
    return all(type(got[key]) is type(want[key]) and got[key] == want[key] for key in want)


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not dict or output.keys() != expected.keys():
        return "not an object with the keys offered and pick"
    rows, pick = output["offered"], output["pick"]
    if type(rows) is not list or len(rows) != len(expected["offered"]):
        return f"offered is not a list of {len(expected['offered'])} releases"
    for i, (got, want) in enumerate(zip(rows, expected["offered"])):
        if not _same(got, want):
            return f"offered {i} is not {want}"
    if pick is not None if expected["pick"] is None else not _same(pick, expected["pick"]):
        return f"pick is not {expected['pick']}"
    return None
