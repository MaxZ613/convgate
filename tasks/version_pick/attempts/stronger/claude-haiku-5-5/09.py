import re
from datetime import date

_STAGE_ORDER = {"preview": 0, "beta": 1, "rc": 2, "fin": 3, "fix": 4}
_VER_RE = re.compile(r"^(\d+(?:\.\d+){0,3})(?:-(preview|beta|rc|fix)(\d{1,2})?)?$")


def _parse(s):
    m = _VER_RE.match(s)
    if not m:
        raise ValueError("bad version: " + s)
    nums_s, stage, counter = m.group(1), m.group(2), m.group(3)
    parts = [int(p) for p in nums_s.split(".")]
    for p in parts:
        if p > 999:
            raise ValueError("bad version part")
    parts = parts + [0] * (4 - len(parts))
    if stage is None:
        st = _STAGE_ORDER["fin"]
        cnt = 0
    else:
        st = _STAGE_ORDER[stage]
        cnt = int(counter) if counter is not None else 1
    return {
        "nums": tuple(parts),
        "stage": st,
        "cnt": cnt,
        "unfinished": stage in ("preview", "beta", "rc"),
        "nparts": len(nums_s.split(".")),
        "fix": stage == "fix",
        "text": s,
    }


def _key(v):
    return (v["nums"], v["stage"], v["cnt"])


def _cmp(a, b):
    ka, kb = _key(a), _key(b)
    return (ka > kb) - (ka < kb)


def _cut(v, n):
    return tuple(v["nums"][:n])


def solve(data):
    releases = data.get("releases", []) or []
    limits = data.get("limits", []) or []
    current_s = data.get("current")
    today = date.fromisoformat(data["today"])
    wait = int(data["wait"])

    parsed_limits = [(l["kind"], _parse(l["version"])) for l in limits]
    cur = _parse(current_s) if current_s is not None else None

    rels = []
    for r in releases:
        v = _parse(r["version"])
        rels.append({
            "v": v,
            "build": int(r["build"]),
            "released": date.fromisoformat(r["released"]),
            "withdrawn": bool(r["withdrawn"]),
        })

    def meets_limits(v):
        for kind, lv in parsed_limits:
            if kind == "from":
                if _cmp(v, lv) < 0:
                    return False
            elif kind == "below":
                if _cmp(v, lv) >= 0:
                    return False
                if lv["nparts"] >= 0 and lv["stage"] == _STAGE_ORDER["fin"] and lv["cnt"] == 0:
                    # V has no stage: unfinished versions with same number also excluded
                    if v["unfinished"] and v["nums"] == lv["nums"]:
                        return False
            elif kind == "upto":
                if _cut(v, lv["nparts"]) > _cut(lv, lv["nparts"]):
                    return False
            elif kind == "not":
                if _cmp(v, lv) == 0:
                    return False
        return True

    def unfinished_allowed(v):
        # unfinished allowed only if a 'from' limit has unfinished version with same number
        for kind, lv in parsed_limits:
            if kind == "from" and lv["unfinished"] and lv["nums"] == v["nums"]:
                return True
        return False

    on_offer = []
    for r in rels:
        v = r["v"]
        if not meets_limits(v):
            continue
        if v["unfinished"] and not unfinished_allowed(v):
            continue
        if r["withdrawn"] and (cur is None or _cmp(v, cur) != 0):
            continue
        if not v["fix"]:
            days = (today - r["released"]).days
            if not (days > wait):
                continue
        on_offer.append(r)

    def sort_key(r):
        return (_key(r["v"]), r["build"])

    offered_sorted = sorted(on_offer, key=sort_key)
    offered_out = [{"version": r["v"]["text"], "build": r["build"]}
                   for r in sorted(on_offer, key=sort_key, reverse=True)]

    # Note: equal versions listed by build lowest first.
    offered_out = []
    groups = {}
    for r in on_offer:
        groups.setdefault(_key(r["v"]), []).append(r)
    for k in sorted(groups.keys(), reverse=True):
        for r in sorted(groups[k], key=lambda x: x["build"]):
            offered_out.append({"version": r["v"]["text"], "build": r["build"]})

    candidates = [r for r in on_offer if cur is None or _cmp(r["v"], cur) >= 0]
    pick = None
    if candidates:
        lines = {r["v"]["nums"][0] for r in candidates}
        line = min(lines) if cur is not None else max(lines)
        in_line = [r for r in candidates if r["v"]["nums"][0] == line]
        best = max(in_line, key=lambda r: (_key(r["v"]), r["build"]))
        pick = {"version": best["v"]["text"], "build": best["build"]}

    return {"offered": offered_out, "pick": pick}
