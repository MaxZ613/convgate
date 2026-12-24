"""Group once by (window, key), sort all groups together, and deal them out until a window is full."""
from itertools import groupby


def solve(data):
    start, width, count, k = (data[name] for name in ("start", "width", "count", "k"))
    tagged = sorted(
        (divmod(event["t"] - start, width)[0], event["key"], event["value"])
        for event in data["events"]
        if start <= event["t"] <= start + width * count - 1
    )
    groups = [
        (sum(value for _, _, value in group), window, key)
        for (window, key), group in groupby(tagged, key=lambda item: item[:2])
    ]
    groups.sort(key=lambda group: group[0], reverse=True)
    answer = [[] for _ in range(count)]
    for total, window, key in groups:
        if len(answer[window]) < k:
            answer[window].append([key, total])
    return answer
