import re
from datetime import date

_STAGE_ORDER = {"preview": 0, "beta": 1, "rc": 2, "none": 3, "fix": 4}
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
        stage_key = _STAGE_ORDER["none"]
        counter = 0
        finished = True
        unfinished_stage = False
    else:
        stage_key = _STAGE_ORDER[stage]
        if m.group(3) is not None:
            counter = int(m.group(3))
        else:
            counter = 1
        finished = stage not in ("preview", "beta", "rc")
        unfinished_stage = not finished
    return {
        "nums": tuple(nums),
        "stage": stage_key,
        "counter": counter,
        "finished": finished,
        "stage_name": stage,
        "written": len(m.group(1).split(".")),
    }


def _key(p):
    return (p["nums"], p["stage"], p["counter"])


def _cmp(a, b):
    ka, kb = _key(a), _key(b)
    return (ka > kb) - (ka < kb)


def solve(data):
    today = date.fromisoformat(data["today"])
    wait = data["wait"]
    current_raw = data.get("current")
    current = _parse(current_raw) if current_raw is not None else None

    limits = []
    for lim in data.get("limits", []):
        limits.append((lim["kind"], _parse(lim["version"]), lim["version"]))

    def meets(rel_p):
        for kind, v, _raw in limits:
            if kind == "from":
                if _cmp(rel_p, v) < 0:
                    return False
            elif kind == "below":
                if _cmp(rel_p, v) >= 0:
                    return False
                if not v["finished"] and False:
                    pass
                # unfinished versions with the same number as V don't meet it
                if v["stage_name"] is None and not rel_p["finished"] \
                        and rel_p["nums"] == v["nums"]:
                    return False
            elif kind == "upto":
                w = v["written"]
                if rel_p["nums"][:w] > v["nums"][:w]:
                    return False
            elif kind == "not":
                if _cmp(rel_p, v) == 0:
                    return False
        return True

    # Precompute from-limits with unfinished versions for unfinished rule
    from_unfinished_numbers = set()
    for kind, v, _raw in limits:
        if kind == "from" and not v["finished"]:
            from_unfinished_numbers.add(v["nums"])

    releases = []
    for r in data.get("releases", []):
        p = _parse(r["version"])
        releases.append((r, p))

    on_offer = []
    for r, p in releases:
        if not meets(p):
            continue
        if not p["finished"]:
            if p["nums"] not in from_unfinished_numbers:
                continue
        if r["withdrawn"]:
            if current is None or _cmp(p, current) != 0:
                continue
        if p["stage_name"] != "fix":
            released = date.fromisoformat(r["released"])
            days = (today - released).days
            if not (days > wait):
                continue
        on_offer.append((r, p))

    # Sort: highest version first, equal versions by build ascending
    on_offer.sort(key=lambda t: (_key(t[1]), -t[0]["build"]), reverse=True)
    # ensure ordering: highest version first; equal versions build ascending
    on_offer.sort(key=lambda t: (tuple(-x for x in t[1]["nums"]),
                                 -t[1]["stage"], -t[1]["counter"],
                                 t[0]["build"]))

    offered = [{"version": r["version"], "build": r["build"]} for r, _p in on_offer]

    candidates = []
    for r, p in on_offer:
        if current is not None and _cmp(p, current) < 0:
            continue
        candidates.append((r, p))

    pick = None
    if candidates:
        lines = sorted({p["nums"][0] for _r, p in candidates})
        if current is not None:
            line = lines[0]
        else:
            line = lines[-1]
        in_line = [(r, p) for r, p in candidates if p["nums"][0] == line]
        best = None
        for r, p in in_line:
            if best is None:
                best = (r, p)
            else:
                c = _cmp(p, best[1])
                if c > 0 or (c == 0 and r["build"] > best[0]["build"]):
                    best = (r, p)
        pick = {"version": best[0]["version"], "build": best[0]["build"]}

    return {"offered": offered, "pick": pick}
