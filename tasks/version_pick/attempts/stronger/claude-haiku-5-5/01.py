import re
from datetime import date

STAGE_RANK = {"preview": 0, "beta": 1, "rc": 2, "fin": 3, "fix": 4}
VER_RE = re.compile(r'^(\d+(?:\.\d+){0,3})(?:-(preview|beta|rc|fix)(\d{1,2})?)?$')


def _parse(s):
    m = VER_RE.match(s)
    if not m:
        raise ValueError("bad version: " + s)
    nums = [int(p) for p in m.group(1).split(".")]
    while len(nums) < 4:
        nums.append(0)
    # strip trailing zeros for "parts not written" semantics; equality handled by padding
    if m.group(2) is None:
        stage = "fin"
        counter = 0
    else:
        stage = m.group(2)
        counter = int(m.group(3)) if m.group(3) is not None else 1
    return {
        "nums": tuple(nums),
        "stage": stage,
        "rank": STAGE_RANK[stage],
        "counter": counter,
        "written": len(m.group(1).split(".")),
        "unfinished": stage in ("preview", "beta", "rc"),
    }


def _key(p):
    return (p["nums"], p["rank"], p["counter"])


def _cmp(a, b):
    ka, kb = _key(a), _key(b)
    return (ka > kb) - (ka < kb)


def _d(s):
    y, m, dd = s.split("-")
    return date(int(y), int(m), int(dd))


def solve(data):
    releases = []
    for r in data["releases"]:
        releases.append({
            "raw": r["version"],
            "p": _parse(r["version"]),
            "build": r["build"],
            "released": _d(r["released"]),
            "withdrawn": r["withdrawn"],
        })
    limits = [{"kind": l["kind"], "p": _parse(l["version"]), "raw": l["version"]} for l in data["limits"]]
    current = _parse(data["current"]) if data["current"] is not None else None
    today = _d(data["today"])
    wait = data["wait"]

    def meets(rel):
        p = rel["p"]
        for lim in limits:
            k = lim["kind"]
            v = lim["p"]
            if k == "from":
                if _cmp(p, v) < 0:
                    return False
            elif k == "below":
                if _cmp(p, v) >= 0:
                    return False
                if v["written"] > 0 and not v["unfinished"] and v["rank"] == 3:
                    # no stage on V: unfinished releases with same number don't meet
                    if p["nums"] == v["nums"] and p["unfinished"]:
                        return False
            elif k == "upto":
                n = v["written"]
                if p["nums"][:n] > v["nums"][:n]:
                    return False
            elif k == "not":
                if _cmp(p, v) == 0:
                    return False
        return True

    def on_offer(rel):
        p = rel["p"]
        if not meets(rel):
            return False
        if p["unfinished"]:
            ok = False
            for lim in limits:
                if lim["kind"] == "from" and lim["p"]["unfinished"] and lim["p"]["nums"] == p["nums"]:
                    ok = True
                    break
            if not ok:
                return False
        if rel["withdrawn"]:
            if current is None or _cmp(p, current) != 0:
                return False
        if p["stage"] != "fix":
            days = (today - rel["released"]).days
            if not (days > wait):
                return False
        return True

    offered_rels = [r for r in releases if on_offer(r)]

    offered_rels.sort(key=lambda r: (r["p"]["nums"], r["p"]["rank"], r["p"]["counter"], r["build"]), reverse=True)
    # highest version first; equal versions by build ascending
    offered_rels.sort(key=lambda r: (tuple(-x for x in r["p"]["nums"]), -r["p"]["rank"], -r["p"]["counter"], r["build"]))

    offered = [{"version": r["raw"], "build": r["build"]} for r in offered_rels]

    cands = [r for r in offered_rels if current is None or _cmp(r["p"], current) >= 0]
    pick = None
    if cands:
        lines = sorted(set(r["p"]["nums"][0] for r in cands))
        line = lines[0] if current is not None else lines[-1]
        in_line = [r for r in cands if r["p"]["nums"][0] == line]
        best = max(in_line, key=lambda r: (_key(r["p"]), r["build"]))
        pick = {"version": best["raw"], "build": best["build"]}

    return {"offered": offered, "pick": pick}
