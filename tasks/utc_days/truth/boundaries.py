"""How often each generator hits the cases that matter. Run it: python tasks/utc_days/truth/boundaries.py"""
import random
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

DAY = timedelta(days=1)


def cases(data):
    """The names of the boundary cases this input holds."""
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    found = set()
    if not data["events"]:
        found.add("no events")
    if len(data["events"]) > 50:
        found.add("over 50 events")
    if any(event["at"].endswith(("+00:00", "-00:00")) for event in data["events"]):
        found.add("+00:00 or -00:00")
    totals, written, copies = Counter(), defaultdict(set), Counter()
    for event in data["events"]:
        local = datetime.fromisoformat(event["at"])
        utc = local.astimezone(timezone.utc)
        here, day = local.date(), utc.date()
        totals[day] += event["value"]
        written[utc].add(local.utcoffset())
        if first <= day <= last and event["value"]:
            copies[event["at"], event["value"]] += 1

        second = utc.hour * 3600 + utc.minute * 60 + utc.second
        if second in (0, 1, 86399):
            found.add({0: "at midnight UTC", 1: "one second after midnight UTC",
                       86399: "one second before midnight UTC"}[second])
        minutes = local.utcoffset() // timedelta(minutes=1)
        if minutes % 60 == 30:
            found.add("half-hour offset")
        if minutes % 60 in (15, 45):
            found.add("quarter-hour offset")
        if day != here:
            found.add("moved to the day before" if day < here else "moved to the day after")
            if day.month != here.month:
                found.add("moved across a month's end")
            if day.year != here.year:
                found.add("moved across a year's end")
            if (2, 29) in ((day.month, day.day), (here.month, here.day)):
                found.add("moved to or from a leap day")
            if first <= here <= last and not first <= day <= last:
                found.add("moved out of the range")
            if first <= day <= last and not first <= here <= last:
                found.add("moved into the range")
        for name, edge in (("on the first day", first), ("on the last day", last),
                           ("on the day before the first", first - DAY), ("on the day after the last", last + DAY)):
            if day == edge:
                found.add(name)
    if any(len(offsets) > 1 for offsets in written.values()):
        found.add("one instant with different offsets")
    days = {first + n * DAY for n in range((last - first).days + 1)}
    if max(copies.values(), default=0) > 1:
        found.add("identical events in the range")
    if len(days) == 400:
        found.add("a range of 400 days")
    if days & {date(1900, 2, 28), date(2100, 2, 28)}:
        found.add("28 February 1900 or 2100 in the range")
    if days & {date(1900, 1, 1), date(2100, 12, 31)}:
        found.add("first or last allowed day in the range")
    if any(abs(totals[day]) >= 2**31 for day in days & set(totals)):
        found.add("a total beyond 32 bits")
    if days - set(totals):
        found.add("a day with no events")
    if any(day in days and total == 0 for day, total in totals.items()):
        found.add("a day whose events add up to 0")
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
    print(f"{'case':<40}{f'random (of {graders.N})':>18}{f'truth (of {truth.N})':>18}")
    for case in sorted(ours | theirs):
        print(f"{case:<40}{ours[case]:>18}{theirs[case]:>18}")
