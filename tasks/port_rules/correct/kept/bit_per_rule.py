"""Sweeps over the ports with one bit per rule, and finds the deciding rule and the limit with operations on bits."""

from itertools import groupby

END = 65536


def bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length()
        mask ^= low


def solve(data):
    rules = data["rules"]
    toggles = {"tcp": {1: 0}, "udp": {1: 0}}
    kinds = {"open": 0, "close": 0, "reset": 0}
    finals = 0
    protocol = "any"
    for index, rule in enumerate(rules):
        protocol = rule["protocol"] or protocol
        if not rule["enabled"]:
            continue
        bit = 1 << index
        kinds[rule["action"]] |= bit
        if rule["final"]:
            finals |= bit
        start = rule["from"]
        stop = (rule["to"] or start) + 1
        for name in ("tcp", "udp") if protocol == "any" else (protocol,):
            points = toggles[name]
            points[start] = points.get(start, 0) ^ bit
            points[stop] = points.get(stop, 0) ^ bit

    def judge(mask):
        """(state, limit, deciding rule), the state being "open", "close" or "unset" for closed by default."""
        ends = mask & finals
        if ends:
            first_final = ends & -ends
            mask &= 2 * first_final - 1
        last_reset = (mask & kinds["reset"]).bit_length()
        mask = mask >> last_reset << last_reset
        number = mask.bit_length()
        if number == 0:
            return ("open" if data["default"] == "open" else "unset"), None, 0
        if kinds["close"] >> (number - 1) & 1:
            return "close", None, number
        limits = [rules[n - 1]["limit"] for n in bits(mask & kinds["open"])]
        return "open", min((limit for limit in limits if limit is not None), default=None), number

    result = {}
    for name, points in toggles.items():
        blocks = []
        mask = 0
        ports = sorted(port for port in points if port < END)
        for start, stop in zip(ports, ports[1:] + [END]):
            mask ^= points[start]
            blocks.append((start, stop, *judge(mask)))

        # Runs of blocks with the same state and limit; a short run closed by default may be bridged.
        runs = []
        for (state, limit), group in groupby(blocks, key=lambda block: block[2:4]):
            group = list(group)
            tally = {}
            for start, stop, _, _, number in group:
                tally[number] = tally.get(number, 0) + stop - start
            runs.append((state, limit, group[0][0], group[-1][1], tally))

        listed = []
        for position, (state, limit, start, stop, tally) in enumerate(runs):
            if state != "open":
                continue
            if position >= 2 and listed:
                gap = runs[position - 1]
                before = runs[position - 2]
                bridged = gap[0] == "unset" and gap[3] - gap[2] <= data["max_gap"]
                if bridged and before[0] == "open" and before[1] == limit:
                    listed[-1]["stop"] = stop
                    for number, size in tally.items():
                        listed[-1]["tally"][number] = listed[-1]["tally"].get(number, 0) + size
                    continue
            listed.append({"start": start, "stop": stop, "limit": limit, "tally": tally})

        ranges = []
        for entry in listed:
            _, number = max((size, number) for number, size in entry["tally"].items())
            ranges.append({"from": entry["start"], "to": entry["stop"] - 1, "limit": entry["limit"], "rule": number})
        result[name] = {"open": sum(run[3] - run[2] for run in runs if run[0] == "open"), "ranges": ranges}
    return result
