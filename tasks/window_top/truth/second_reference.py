"""A second reference and check, written from spec.md alone. Shares no code or method with check.py."""


def _window(data, i):
    """(keys, total of a key) for window i, by scanning all events."""
    low = data["start"] + i * data["width"]
    high = low + data["width"]
    inside = [e for e in data["events"] if low <= e["t"] < high]
    return {e["key"] for e in inside}, lambda key: sum(e["value"] for e in inside if e["key"] == key)


def reference(data):
    """Takes the best remaining key k times; ties go to the alphabetically last key."""
    answer = []
    for i in range(data["count"]):
        keys, total = _window(data, i)
        pairs = []
        while keys and len(pairs) < data["k"]:
            best = max(keys, key=lambda key: (total(key), key))
            keys.remove(best)
            pairs.append([best, total(best)])
        answer.append(pairs)
    return answer


def check(data, output):
    """Why `output` is wrong, or None. Judges each pair by its rank: how many keys beat it, how many at least equal it."""
    if not isinstance(output, list) or len(output) != data["count"]:
        return "wrong number of windows"
    for i, pairs in enumerate(output):
        keys, total = _window(data, i)
        if not isinstance(pairs, list) or len(pairs) != min(data["k"], len(keys)):
            return f"window {i}: wrong number of pairs"
        true_totals = {key: total(key) for key in keys}
        for place, pair in enumerate(pairs):
            if not isinstance(pair, list) or len(pair) != 2:
                return f"window {i}: not a pair"
            key, value = pair
            if not isinstance(key, str) or not isinstance(value, int) or isinstance(value, bool):
                return f"window {i}: wrong types"
            if key not in keys:
                return f"window {i}: unknown or repeated key"
            keys.remove(key)
            if value != true_totals[key]:
                return f"window {i}: wrong total"
            better = sum(other > value for other in true_totals.values())
            at_least = sum(other >= value for other in true_totals.values())
            if not better <= place < at_least:
                return f"window {i}: wrong place"
    return None
