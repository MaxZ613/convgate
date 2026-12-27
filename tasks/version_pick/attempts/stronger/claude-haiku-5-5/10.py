import re
from datetime import date

_STAGE_ORDER = {"preview": 0, "beta": 1, "rc": 2, "fin": 3, "fix": 4}
_VER_RE = re.compile(r"^(\d+(?:\.\d+){0,3})(?:-(preview|beta|rc|fix)(\d{1,2})?)?$")


def _parse(s):
    m = _VER_RE.match(s)
    if not m:
        raise ValueError(s)
    nums = [int(p) for p in m.group(1).split(".")]
    nums += [0] * (4 - len(nums))
    if m.group(2) is None:
        stage = "fin"
        counter = 0
    else:
        stage = m.group(2)
        counter = int(m.group(3)) if m.group(3) is not None else 1
    return tuple(nums), _STAGE_ORDER[stage], counter, stage


def _key(s):
    nums, st, cnt, _ = _parse(s)
    return (nums, st, cnt)


def _cmp(a, b):
    ka, kb = _key(a), _key(b)
    return (ka > kb) - (ka < kb)


def _unfinished(s):
    return _parse(s)[3] in ("preview", "beta", "rc")


def _num_prefix(s, n):
    nums = _parse(s)[0]
    return nums[:n]


def _meets(version, limit):
    kind = limit["kind"]
    v = limit["version"]
    if kind == "from":
        return _cmp(version, v) >= 0
    if kind == "below":
        if _cmp(version, v) >= 0:
            return False
        if _parse(v)[3] == "fin":
            # V has no stage: unfinished versions with same number are excluded
            if _parse(version)[0] == _parse(v)[0] and _unfinished(version):
                return False
        return True
    if kind == "upto":
        n = len(v.split("."))
        vn = _parse(v)[0][:n]
        return _num_prefix(version, n) <= vn
    if kind == "not":
        return _cmp(version, v) != 0
    raise ValueError(kind)


def solve(data):
    releases = data["releases"]
    limits = data["limits"]
    current = data["current"]
    today = date.fromisoformat(data["today"])
    wait = data["wait"]

    from_limits = [l for l in limits if l["kind"] == "from"]

    on_offer = []
    for r in releases:
        ver = r["version"]
        if not all(_meets(ver, l) for l in limits):
            continue
        parsed = _parse(ver)
        stage = parsed[3]
        if stage in ("preview", "beta", "rc"):
            allowed = False
            num = parsed[0]
            for fl in from_limits:
                fp = _parse(fl["version"])
                if fp[3] in ("preview", "beta", "rc") and fp[0] == num:
                    allowed = True
                    break
            if not allowed:
                continue
        if r["withdrawn"]:
            if current is None or _cmp(ver, current) != 0:
                continue
        if stage != "fix":
            released = date.fromisoformat(r["released"])
            if (today - released).days <= wait:
                continue
        on_offer.append(r)

    def sort_key(r):
        return (_key(r["version"]), r["build"])

    # offered: highest version first, equal versions by build ascending
    offered_sorted = sorted(
        on_offer,
        key=lambda r: (_key(r["version"]), -r["build"]),
        reverse=True,
    )
    # reverse=True with -build gives: version desc, then build asc
    offered_out = [{"version": r["version"], "build": r["build"]} for r in offered_sorted]

    candidates = [
        r for r in on_offer
        if current is None or _cmp(r["version"], current) >= 0
    ]

    pick = None
    if candidates:
        lines = {_parse(r["version"])[0][0] for r in candidates}
        if current is None:
            line = max(lines)
        else:
            line = min(lines)
        in_line = [r for r in candidates if _parse(r["version"])[0][0] == line]
        best = max(in_line, key=sort_key)
        pick = {"version": best["version"], "build": best["build"]}

    return {"offered": offered_out, "pick": pick}
