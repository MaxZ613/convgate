import re
from datetime import date

_STAGE_RANK = {"preview": 0, "beta": 1, "rc": 2, "": 3, "fix": 4}
_VER_RE = re.compile(r"^(\d+(?:\.\d+){0,3})(?:-(preview|beta|rc|fix)(\d{1,2})?|-?)?$")


def _parse(v):
    m = _VER_RE.match(v)
    if not m:
        raise ValueError("bad version: " + v)
    nums = [int(p) for p in m.group(1).split(".")]
    while len(nums) < 4:
        nums.append(0)
    stage = m.group(2) or ""
    if stage == "" and m.group(0).endswith("-"):
        stage = ""
    if m.group(2):
        counter = int(m.group(3)) if m.group(3) else 1
    else:
        counter = 0
    srank = _STAGE_RANK[stage]
    return (tuple(nums), srank, counter)


def _finished(key):
    return key[1] >= 3


def _number_parts_written(v):
    m = _VER_RE.match(v)
    return len(m.group(1).split("."))


def _cmp(a, b):
    return (a > b) - (a < b)


def _meets(rel_key, limit):
    kind = limit["kind"]
    vkey = _parse(limit["version"])
    if kind == "from":
        return rel_key >= vkey
    if kind == "below":
        if rel_key >= vkey:
            return False
        # unfinished versions with same number as V don't meet a stageless V
        if vkey[1] == 3 and rel_key[0] == vkey[0] and not _finished(rel_key):
            return False
        return True
    if kind == "upto":
        n = _number_parts_written(limit["version"])
        return rel_key[0][:n] <= vkey[0][:n]
    if kind == "not":
        return rel_key != vkey
    raise ValueError("bad kind")


def solve(data):
    releases = data["releases"]
    limits = data["limits"]
    current = data["current"]
    today = date.fromisoformat(data["today"])
    wait = data["wait"]

    cur_key = _parse(current) if current is not None else None

    from_limits = [l for l in limits if l["kind"] == "from"]

    def on_offer(r):
        key = _parse(r["version"])
        if not _finished(key):
            ok_unfinished = False
            for l in from_limits:
                lk = _parse(l["version"])
                if lk[1] < 3 and lk[0] == key[0]:
                    ok_unfinished = True
                    break
            if not ok_unfinished:
                return None
        if r["withdrawn"]:
            if cur_key is None or key != cur_key:
                return None
        if key[1] != 4:
            released = date.fromisoformat(r["released"])
            elapsed = (today - released).days
            if not elapsed > wait:
                return None
        for l in limits:
            if not _meets(key, l):
                return None
        return key

    offered = []
    for r in releases:
        key = on_offer(r)
        if key is not None:
            offered.append((key, r))

    offered.sort(key=lambda t: (t[0][0], t[0][1], t[0][2], t[1]["build"]))
    # sort versions ascending by key, build ascending; output highest version first
    offered_sorted = sorted(offered, key=lambda t: (t[0], t[1]["build"]))
    offered_sorted.reverse()
    # reverse flips build order among equal versions; restore build ascending for ties
    out_list = []
    i = 0
    items = sorted(offered, key=lambda t: (t[0], t[1]["build"]), reverse=True)
    # group by version for build-ascending within equal versions
    groups = []
    for key, r in items:
        if groups and groups[-1][0] == key:
            groups[-1][1].append(r)
        else:
            groups.append((key, [r]))
    for key, rs in groups:
        for r in sorted(rs, key=lambda x: x["build"]):
            out_list.append({"version": r["version"], "build": r["build"]})

    eligible = []
    for key, r in offered:
        if cur_key is None or key >= cur_key:
            eligible.append((key, r))

    pick = None
    if eligible:
        if cur_key is None:
            line = max(k[0][0] for k, _ in eligible)
        else:
            line = min(k[0][0] for k, _ in eligible)
        in_line = [(k, r) for k, r in eligible if k[0][0] == line]
        best_key = max(k for k, _ in in_line)
        cands = [r for k, r in in_line if k == best_key]
        best = max(cands, key=lambda r: r["build"])
        pick = {"version": best["version"], "build": best["build"]}

    return {"offered": out_list, "pick": pick}
