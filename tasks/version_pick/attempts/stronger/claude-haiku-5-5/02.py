import re
from datetime import date

_STAGE_ORDER = {"preview": 0, "beta": 1, "rc": 2, "fin": 3, "fix": 4}
_VER_RE = re.compile(r"^(\d+(?:\.\d+){0,3})(?:-(preview|beta|rc|fix)(\d{1,2})?)?$")


def _parse(s):
    m = _VER_RE.match(s)
    if not m:
        raise ValueError("bad version: " + s)
    nums = [int(p) for p in m.group(1).split(".")]
    while len(nums) < 4:
        nums.append(0)
    stage = m.group(2)
    if stage is None:
        st, cnt = _STAGE_ORDER["fin"], 0
    else:
        st = _STAGE_ORDER[stage]
        cnt = int(m.group(3)) if m.group(3) is not None else 1
    return tuple(nums), st, cnt


def _key(s):
    nums, st, cnt = _parse(s)
    return (nums, st, cnt)


def _cmp(a, b):
    ka, kb = _key(a), _key(b)
    return (ka > kb) - (ka < kb)


def _unfinished(s):
    _, st, _ = _parse(s)
    return st < _STAGE_ORDER["fin"]


def _number_parts(s):
    return len(s.split("-", 1)[0].split("."))


def _meets(v, limits):
    vk = _parse(v)
    for lim in limits:
        kind, lv = lim["kind"], lim["version"]
        if kind == "from":
            if _cmp(v, lv) < 0:
                return False
        elif kind == "below":
            if _cmp(v, lv) >= 0:
                return False
            # unfinished versions with same number as V are excluded if V has no stage
            if "-" not in lv:
                lnums = _parse(lv)[0]
                if vk[0] == lnums and vk[1] < _STAGE_ORDER["fin"]:
                    return False
        elif kind == "upto":
            n = _number_parts(lv)
            lnums = _parse(lv)[0][:n]
            if vk[0][:n] > lnums:
                return False
        elif kind == "not":
            if _cmp(v, lv) == 0:
                return False
    return True


def solve(data):
    releases = data.get("releases", [])
    limits = data.get("limits", [])
    current = data.get("current")
    today = date.fromisoformat(data["today"])
    wait = data["wait"]

    from_limits = [l for l in limits if l["kind"] == "from"]

    def on_offer(r):
        v = r["version"]
        if not _meets(v, limits):
            return False
        unf = _unfinished(v)
        if unf:
            vnums = _parse(v)[0]
            allowed = any(
                _unfinished(l["version"]) and _parse(l["version"])[0] == vnums
                for l in from_limits
            )
            if not allowed:
                return False
        if r["withdrawn"] and (current is None or _cmp(v, current) != 0):
            return False
        _, st, _ = _parse(v)
        if st != _STAGE_ORDER["fix"]:
            rel = date.fromisoformat(r["released"])
            if (today - rel).days <= wait:
                return False
        return True

    avail = [r for r in releases if on_offer(r)]

    def sort_key(r):
        return (_key(r["version"]), r["build"])

    offered_sorted = sorted(avail, key=sort_key)
    offered = [
        {"version": r["version"], "build": r["build"]}
        for r in sorted(avail, key=sort_key, reverse=True)
    ]
    # ties: same version -> build lowest first
    offered = []
    groups = {}
    for r in avail:
        groups.setdefault(_key(r["version"]), []).append(r)
    for k in sorted(groups.keys(), reverse=True):
        for r in sorted(groups[k], key=lambda x: x["build"]):
            offered.append({"version": r["version"], "build": r["build"]})

    if current is not None:
        cand = [r for r in avail if _cmp(r["version"], current) >= 0]
    else:
        cand = list(avail)

    pick = None
    if cand:
        lines = sorted({_parse(r["version"])[0][0] for r in cand})
        line = lines[0] if current is not None else lines[-1]
        in_line = [r for r in cand if _parse(r["version"])[0][0] == line]
        best = max(in_line, key=sort_key)
        pick = {"version": best["version"], "build": best["build"]}

    return {"offered": offered, "pick": pick}
