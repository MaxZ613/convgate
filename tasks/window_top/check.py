"""The reference answer, and the check the graders use. The check accepts every answer spec.md allows."""


def _totals(data):
    """One {key: total} per window."""
    windows = [{} for _ in range(data["count"])]
    for event in data["events"]:
        i = (event["t"] - data["start"]) // data["width"]
        if 0 <= i < data["count"]:
            windows[i][event["key"]] = windows[i].get(event["key"], 0) + event["value"]
    return windows


def reference(data):
    return [
        [[key, total] for key, total in sorted(totals.items(), key=lambda item: -item[1])[: data["k"]]]
        for totals in _totals(data)
    ]


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    if type(output) is not list or len(output) != data["count"]:
        return f"not a list of {data['count']} lists"
    for i, (pairs, totals) in enumerate(zip(output, _totals(data))):
        if type(pairs) is not list:
            return f"window {i}: not a list"
        for pair in pairs:
            if type(pair) is not list or len(pair) != 2 or type(pair[0]) is not str or type(pair[1]) is not int:
                return f"window {i}: {pair!r} is not a [string, integer] pair"
            if pair[0] not in totals:
                return f"window {i}: key {pair[0]!r} has no event here"
            if pair[1] != totals[pair[0]]:
                return f"window {i}: key {pair[0]!r} has total {totals[pair[0]]}, not {pair[1]}"
        if len({key for key, _ in pairs}) != len(pairs):
            return f"window {i}: a key appears twice"
        # Every pair is real, so only the sequence of totals is left to compare. Ties can't change it.
        best = sorted(totals.values(), reverse=True)[: data["k"]]
        if [total for _, total in pairs] != best:
            return f"window {i}: totals {[total for _, total in pairs]}, not {best}"
    return None
