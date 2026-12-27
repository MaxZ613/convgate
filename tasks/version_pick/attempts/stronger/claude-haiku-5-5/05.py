import re
from datetime import date

_STAGE_RANK = {"preview": 0, "beta": 1, "rc": 2, "": 3, "fix": 4}
_VER_RE = re.compile(r"^(\d+(?:\.\d+){0,3})(?:-(preview|beta|rc|fix)(\d{0,2}))?$")


def _parse(s):
    m = _VER_RE.match(s)
    if not m:
        raise ValueError("bad version: " + s)
    nums = [int(p) for p in m.group(1).split(".")]
    while len(nums) < 4:
        nums.append(0)
    stage = m.group(2) or ""
    if stage == "":
        counter = 0
    else:
        counter = int(m.group(3)) if m.group(3) else 1
    key = (tuple(nums), _STAGE_RANK[stage], counter)
    unfinished = stage in ("preview", "beta", "rc")
    return key, unfinished, tuple(nums), len(m.group(1).split("."))


class _V:
    __slots__ = ("key", "unfinished", "nums", "nparts", "raw")

    def __init__(self, s):
        self.raw = s
        self.key, self.unfinished, self.nums, self.nparts = _parse(s)


def _cmp(a, b):
    if a.key < b.key:
        return -1
    if a.key > b.key:
        return 1
    return 0


def solve(data):
    releases = data.get("releases", [])
    limits = data.get("limits", [])
    current_s = data.get("current")
    today = date.fromisoformat(data["today"])
    wait = data.get("wait", 0)

    cur = _V(current_s) if current_s is not None else None

    lim = []
    for L in limits:
        lim.append((L["kind"], _V(L["version"])))

    from_limits = [v for k, v in lim if k == "from"]

    offered = []
    for r in releases:
        v = _V(r["version"])
        build = r["build"]
        ok = True
        for kind, lv in lim:
            c = _cmp(v, lv)
            if kind == "from":
                if c < 0:
                    ok = False
            elif kind == "below":
                if c >= 0:
                    ok = False
                elif lv.key[1] == 3 and lv.key[2] == 0:
                    # V has no stage: unfinished versions with same number not allowed
                    if v.unfinished and v.nums == lv.nums:
                        ok = False
            elif kind == "upto":
                n = lv.nparts
                if v.nums[:n] > lv.nums[:n]:
                    ok = False
            elif kind == "not":
                if c == 0:
                    ok = False
            if not ok:
                break
        if not ok:
            continue

        if v.unfinished:
            allowed = any(
                fv.unfinished and fv.nums == v.nums and fv.key[1] == v.key[1] or
                (fv.unfinished and fv.nums == v.nums)
                for fv in from_limits
            )
            if not allowed:
                continue

        if r["withdrawn"]:
            if cur is None or _cmp(v, cur) != 0:
                continue

        stage = v.key[1]
        if stage != _STAGE_RANK["fix"]:
            rel = date.fromisoformat(r["released"])
            if (today - rel).days <= wait:
                continue

        offered.append((v, build))

    offered.sort(key=lambda t: (t[0].key, t[1]), reverse=True)

    # ascending sort for build tie-break within equal versions: lowest build first
    offered_sorted = sorted(offered, key=lambda t: t[0].key, reverse=True)
    # rebuild with equal versions ordered by build ascending
    groups = {}
    order = []
    for v, b in offered_sorted:
        if v.key not in groups:
            groups[v.key] = []
            order.append(v.key)
        groups[v.key].append((v, b))
    final = []
    for k in order:
        grp = sorted(groups[k], key=lambda t: t[1])
        final.extend(grp)

    out_offered = [{"version": v.raw, "build": b} for v, b in final]

    takers = []
    for v, b in final:
        if cur is None or _cmp(v, cur) >= 0:
            takers.append((v, b))

    pick = None
    if takers:
        lines = {}
        for v, b in takers:
            lines.setdefault(v.nums[0], []).append((v, b))
        if cur is not None:
            line = min(lines.keys())
        else:
            line = max(lines.keys())
        cands = lines[line]
        best = None
        for v, b in cands:
            if best is None:
                best = (v, b)
            else:
                c = _cmp(v, best[0])
                if c > 0 or (c == 0 and b > best[1]):
                    best = (v, b)
        pick = {"version": best[0].raw, "build": best[1]}

    return {"offered": out_offered, "pick": pick}
