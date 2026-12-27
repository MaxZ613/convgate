import re
from datetime import date

_STAGE_RANK = {"preview": 0, "beta": 1, "rc": 2, "": 3, "fix": 4}
_VER_RE = re.compile(r"^(\d+(?:\.\d+){0,3})(?:-(preview|beta|rc|fix)(\d{1,2})?)?$")


def _parse(s):
    m = _VER_RE.match(s)
    if not m:
        raise ValueError("bad version: " + s)
    nums_raw = m.group(1).split(".")
    nums = [int(x) for x in nums_raw] + [0] * (4 - len(nums_raw))
    stage = m.group(2) or ""
    if stage == "":
        counter = 0
    else:
        counter = int(m.group(3)) if m.group(3) else 1
    rank = _STAGE_RANK[stage]
    key = (tuple(nums), rank, counter)
    unfinished = stage in ("preview", "beta", "rc")
    return {
        "key": key,
        "nums": tuple(nums),
        "nparts": len(nums_raw),
        "stage": stage,
        "unfinished": unfinished,
    }


def _cmp(a, b):
    ka, kb = a["key"], b["key"]
    return (ka > kb) - (ka < kb)


def solve(data):
    releases = data.get("releases", [])
    limits = data.get("limits", [])
    current_s = data.get("current")
    today = date.fromisoformat(data["today"])
    wait = data.get("wait", 0)

    cur = _parse(current_s) if current_s is not None else None

    parsed_limits = []
    for lim in limits:
        parsed_limits.append((lim["kind"], _parse(lim["version"]), lim["version"]))

    # versions of "from" limits that are unfinished, used for unfinished exemption
    from_unfinished_numbers = set()
    for kind, pv, _ in parsed_limits:
        if kind == "from" and pv["unfinished"]:
            from_unfinished_numbers.add(pv["nums"])

    def meets_limits(pr):
        for kind, pv, _ in parsed_limits:
            if kind == "from":
                if _cmp(pr, pv) < 0:
                    return False
            elif kind == "below":
                c = _cmp(pr, pv)
                if c >= 0:
                    return False
                if pv["stage"] == "" and pr["unfinished"] and pr["nums"] == pv["nums"]:
                    return False
            elif kind == "upto":
                n = pv["nparts"]
                cut = pr["nums"][:n]
                if cut > pv["nums"][:n]:
                    return False
            elif kind == "not":
                if _cmp(pr, pv) == 0:
                    return False
        return True

    on_offer = []
    for r in releases:
        pr = _parse(r["version"])
        if not meets_limits(pr):
            continue
        if pr["unfinished"] and pr["nums"] not in from_unfinished_numbers:
            continue
        if r["withdrawn"] and not (cur is not None and _cmp(pr, cur) == 0):
            continue
        if pr["stage"] != "fix":
            released = date.fromisoformat(r["released"])
            if (today - released).days <= wait:
                continue
        on_offer.append((pr, r))

    def sort_key(item):
        pr, r = item
        return (pr["key"], r["build"])

    # offered: highest version first, equal versions by build ascending
    offered_sorted = sorted(on_offer, key=lambda it: (it[0]["key"], -it[1]["build"]))
    offered_sorted.reverse()
    # after reverse: highest version first; for equal versions build descending
    # need build ascending for equal versions -> fix ordering
    offered_sorted.sort(key=lambda it: (-_key_rank_index(it[0]), it[1]["build"]))
    offered = [{"version": r["version"], "build": r["build"]} for _, r in offered_sorted]

    candidates = [it for it in on_offer if cur is None or _cmp(it[0], cur) >= 0]

    pick = None
    if candidates:
        if cur is not None:
            line = min(it[0]["nums"][0] for it in candidates)
        else:
            line = max(it[0]["nums"][0] for it in candidates)
        in_line = [it for it in candidates if it[0]["nums"][0] == line]
        best = max(in_line, key=lambda it: (it[0]["key"], it[1]["build"]))
        pick = {"version": best[1]["version"], "build": best[1]["build"]}

    return {"offered": offered, "pick": pick}


def _key_rank_index(pr):
    return pr["key"]
