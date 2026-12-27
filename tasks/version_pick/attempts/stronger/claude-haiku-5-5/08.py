import re
from datetime import date

_STAGE_ORDER = {"preview": 0, "beta": 1, "rc": 2, "none": 3, "fix": 4}
_VER_RE = re.compile(r"^(\d+(?:\.\d+){0,3})(?:-(preview|beta|rc|fix)(\d{1,2})?)?$")


def _parse(s):
    m = _VER_RE.match(s)
    if not m:
        raise ValueError("bad version: %r" % (s,))
    nums_s = m.group(1).split(".")
    if any(len(p) > 1 and p[0] == "0" for p in nums_s):
        raise ValueError("leading zero: %r" % (s,))
    nums = [int(p) for p in nums_s]
    nums += [0] * (4 - len(nums))
    stage_name = m.group(2)
    if stage_name is None:
        stage = _STAGE_ORDER["none"]
        counter = 0
        unfinished = False
    else:
        stage = _STAGE_ORDER[stage_name]
        counter = int(m.group(3)) if m.group(3) is not None else 1
        unfinished = stage_name in ("preview", "beta", "rc")
    key = (tuple(nums), stage, counter)
    return {"key": key, "nums": tuple(nums), "unfinished": unfinished,
            "written": len(nums_s), "numlen": len(nums_s)}


def _cmp(a, b):
    ka, kb = a["key"], b["key"]
    return (ka > kb) - (ka < kb)


def _day(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def solve(data):
    releases = data.get("releases", []) or []
    limits = data.get("limits", []) or []
    current_s = data.get("current")
    today = _day(data["today"])
    wait = int(data.get("wait", 0))

    cur = _parse(current_s) if current_s is not None else None

    parsed_limits = []
    for lim in limits:
        parsed_limits.append((lim["kind"], _parse(lim["version"]), lim["version"]))

    # Unfinished "from" limits: their number-with-stage may admit unfinished releases.
    from_unfinished_numbers = set()
    for kind, pv, _ in parsed_limits:
        if kind == "from" and pv["unfinished"]:
            from_unfinished_numbers.add(pv["nums"])

    def meets(rel_v, rel):
        for kind, pv, _ in parsed_limits:
            if kind == "from":
                if _cmp(rel_v, pv) < 0:
                    return False
            elif kind == "below":
                if _cmp(rel_v, pv) >= 0:
                    return False
                if not pv["unfinished"] and pv["key"][2] == 0 and False:
                    pass
                # If V has no stage, unfinished versions with same number are excluded too.
                if pv["key"][1] == _STAGE_ORDER["none"]:
                    if rel_v["nums"] == pv["nums"] and rel_v["unfinished"]:
                        return False
            elif kind == "upto":
                k = pv["numlen"]
                if rel_v["nums"][:k] > pv["nums"][:k]:
                    return False
            elif kind == "not":
                if _cmp(rel_v, pv) == 0:
                    return False
        return True

    on_offer = []
    for r in releases:
        rv = _parse(r["version"])
        if not meets(rv, r):
            continue
        if rv["unfinished"] and rv["nums"] not in from_unfinished_numbers:
            continue
        is_fix = rv["key"][1] == _STAGE_ORDER["fix"]
        if r["withdrawn"]:
            if not (cur is not None and _cmp(rv, cur) == 0):
                continue
        if not is_fix:
            released = _day(r["released"])
            elapsed = (today - released).days
            if not (elapsed > wait):
                continue
        on_offer.append((rv, r))

    # Sort by version descending, then build ascending for ties.
    offered_sorted = sorted(on_offer, key=lambda t: (t[0]["key"], -t[1]["build"]), reverse=True)
    # Equal versions listed by build lowest first: reverse order within equal-version groups.
    offered_sorted = sorted(on_offer, key=lambda t: t[1]["build"])
    offered_sorted = sorted(offered_sorted, key=lambda t: t[0]["key"], reverse=True)
    offered = [{"version": r["version"], "build": r["build"]} for _, r in offered_sorted]

    candidates = [(rv, r) for rv, r in on_offer if cur is None or _cmp(rv, cur) >= 0]
    if not candidates:
        pick = None
    else:
        lines = sorted({rv["nums"][0] for rv, _ in candidates})
        line = lines[0] if cur is not None else lines[-1]
        in_line = [(rv, r) for rv, r in candidates if rv["nums"][0] == line]
        best = in_line[0]
        for rv, r in in_line[1:]:
            c = _cmp(rv, best[0])
            if c > 0 or (c == 0 and r["build"] > best[1]["build"]):
                best = (rv, r)
        pick = {"version": best[1]["version"], "build": best[1]["build"]}

    return {"offered": offered, "pick": pick}
