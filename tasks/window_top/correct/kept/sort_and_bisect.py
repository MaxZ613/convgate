"""Sort the events by time, cut out each window with bisect, and insert each key at its place."""
from bisect import bisect_left, insort


def solve(data):
    events = sorted(data["events"], key=lambda event: event["t"])
    times = [event["t"] for event in events]
    edges = [data["start"] + i * data["width"] for i in range(data["count"] + 1)]
    cuts = [bisect_left(times, edge) for edge in edges]
    answer = []
    for first, last in zip(cuts, cuts[1:]):
        totals = {}
        for event in events[first:last]:
            totals[event["key"]] = totals.get(event["key"], 0) + event["value"]
        ranked = []
        for key, total in totals.items():
            insort(ranked, (-total, key))
        answer.append([[key, -minus] for minus, key in ranked[: data["k"]]])
    return answer
