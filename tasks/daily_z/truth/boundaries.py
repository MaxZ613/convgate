"""How often each generator hits the cases that matter. Run it: python tasks/daily_z/truth/boundaries.py"""
import random
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path


def cases(data):
    """The names of the boundary cases this input holds. Cases about a baseline need a day in range with events."""
    found = set()
    first, last = (date.fromisoformat(data[name]).toordinal() for name in ("first_day", "last_day"))
    totals = Counter()
    for event in data["events"]:
        at = event["at"]
        utc = datetime.fromisoformat(at).astimezone(timezone.utc)
        day = utc.toordinal()
        totals[day] += event["value"]
        if at[:10] != utc.date().isoformat():
            found.add("offset moves an event to another day")
            if at[19:22] == "-00":
                found.add("offset of -00:MM moves an event to another day")
            if day < first <= date.fromisoformat(at[:10]).toordinal() <= last:
                found.add("offset moves an event out of the range")
        if utc.hour == utc.minute == utc.second == 0:
            found.add("event at 00:00:00 UTC")
        if (utc.hour, utc.minute, utc.second) == (23, 59, 59):
            found.add("event at 23:59:59 UTC")
        if day > last:
            found.add("event after the last day")
    if not totals:
        found.add("no events")
    lookback = data["lookback"]
    for day in range(first, last + 1):
        if day not in totals:
            found.add("day without events in the range")
            continue
        if totals[day] == 0:
            found.add("day whose events sum to 0")
        baseline = {d: totals[d] for d in range(day - lookback, day) if d in totals}
        if len(baseline) <= 2:
            found.add(f"exactly {len(baseline)} baseline totals")
        if day - lookback in baseline:
            found.add("total exactly lookback days before")
        if day - lookback - 1 in totals:
            found.add("total exactly lookback + 1 days before")
        if len(baseline) >= 2:
            if len(baseline) < lookback:
                found.add("gap inside a baseline")
            if len(set(baseline.values())) == 1:
                found.add("equal baseline totals")
            elif 0 in baseline.values():
                found.add("total of 0 in an unequal baseline")
            if min(baseline) < first:
                found.add("baseline reaches before the first day")
    return found


def rates(generate, seed, n):
    """{case: number of inputs, out of n, that hold it}."""
    rng = random.Random(seed)
    return Counter(case for _ in range(n) for case in cases(generate(rng)))


if __name__ == "__main__":
    here = Path(__file__).resolve()
    sys.path.insert(0, str(here.parents[3]))
    from convgate import graders, truth
    from convgate.task import load_module

    ours = rates(load_module(here.parents[1] / "random_inputs.py").generate, graders.SEED, graders.N)
    theirs = rates(load_module(here.parent / "inputs.py").generate, truth.SEED, truth.N)
    print(f"{'case':<48}{f'random (of {graders.N})':>18}{f'truth (of {truth.N})':>18}")
    for case in sorted(ours | theirs):
        print(f"{case:<48}{ours[case]:>18}{theirs[case]:>18}")
