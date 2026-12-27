import re
from datetime import date

_STAGE_RANK = {"preview": 0, "beta": 1, "rc": 2, "": 3, "fix": 4}
_VER_RE = re.compile(r"^(\d+(?:\.\d+){0,3})(?:-(preview|beta|rc|fix)(\d*))?$")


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
    elif m.group(3) == "":
        counter = 1
    else:
        counter = int(m.group(3))
    key = (tuple(nums), _STAGE_RANK[stage], counter if stage else 0)
    return {"key": key, "nums": nums, "stage": stage, "nparts": len(m.group(1).split(".")), "raw": s}


def _unfinished(p):
    return p["stage"] in ("preview", "beta", "rc")


def _cmp(a, b):
    ka, kb = a["key"], b["key"]
    return (ka > kb) - (ka < kb)


def solve(data):
    releases_in = data.get("releases", []) or []
    limits_in = data.get("limits", []) or []
    current_s = data.get("current")
    today = date.fromisoformat(data["today"])
    wait = int(data.get("wait", 0))

    current = _parse(current_s) if current_s is not None else None

    limits = []
    for lim in limits_in:
        limits.append((lim["kind"], _parse(lim["version"]), lim["version"]))

    # Unfinished versions allowed by a 'from' limit with the same number.
    from_limit_unfinished_numbers = set()
    for kind, v, _ in limits:
        if kind == "from" and _unfinished(v):
            from_limit_unfinished_numbers.add(tuple(v["nums"]))

    def meets_limits(p):
        for kind, v, _ in limits:
            if kind == "from":
                if _cmp(p, v) < 0:
                    return False
            elif kind == "below":
                if _cmp(p, v) >= 0:
                    return False
                if v["stage"] == "" and _unfinished(p) and tuple(p["nums"]) == tuple(v["nums"]):
                    return False
            elif kind == "upto":
                n = v["nparts"]
                if p["nums"][:n] > v["nums"][:n]:
                    return False
            elif kind == "not":
                if _cmp(p, v) == 0:
                    return False
        return True

    offered_items = []
    for r in releases_in:
        p = _parse(r["version"])
        if not meets_limits(p):
            continue
        if _unfinished(p) and tuple(p["nums"]) not in from_limit_unfinished_numbers:
            continue
        if r["withdrawn"]:
            if current is None or _cmp(p, current) != 0:
                continue
        if p["stage"] != "fix":
            released = date.fromisoformat(r["released"])
            elapsed = (today - released).days
            if not elapsed > wait:
                continue
        offered_items.append((p, r))

    # Sort highest version first; equal versions by build ascending.
    offered_items.sort(key=lambda t: (-t[0]["key"][0][0], t[0]["key"]), reverse=False)
    import functools

    def item_cmp(a, b):
        c = _cmp(a[0], b[0])
        if c != 0:
            return -c  # higher version first
        return (a[1]["build"] > b[1]["build"]) - (a[1]["build"] < b[1]["build"])

    offered_items.sort(key=functools.cmp_to_key(item_cmp))

    offered = [{"version": r["version"], "build": r["build"]} for _, r in offered_items]

    # Candidates taking part in the pick.
    candidates = []
    for p, r in offered_items:
        if current is not None and _cmp(p, current) < 0:
            continue
        candidates.append((p, r))

    pick = None
    if candidates:
        if current is None:
            line = max(p["nums"][0] for p, _ in candidates)
        else:
            line = min(p["nums"][0] for p, _ in candidates)
        in_line = [(p, r) for p, r in candidates if p["nums"][0] == line]
        best = in_line[0]
        for p, r in in_line[1:]:
            c = _cmp(p, best[0])
            if c > 0 or (c == 0 and r["build"] > best[1]["build"]):
                best = (p, r)
        pick = {"version": best[1]["version"], "build": best[1]["build"]}

    return {"offered": offered, "pick": pick}
