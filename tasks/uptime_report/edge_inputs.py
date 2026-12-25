"""The edge grader's inputs: what a careful tester takes from spec.md. See docs/briefs/s3b-before-the-bugs.md.

Edges:
- one-minute: a report whose `end` is its `start`
- meet: the quorum is reached for a single minute, the last of one report and the first of another
- handover: bad minutes that follow each other directly although the reports change
- same-probe: overlapping reports of one probe that reach the quorum only if counted as two
- gap-equal: two stretches with exactly `join_gap` minutes between them
- gap-over: two stretches with one minute more between them
- gap-chain: three or more stretches in one incident
- length-equal: an incident of exactly `min_length` minutes
- length-below: one a minute shorter
- length-joined: an incident that is long enough only because its stretches were joined
- month-last: an incident that starts in the last minute of a month
- month-first: an incident that starts in the first minute of a month
- month-cross: an incident that runs from one month of the report into the next
- month-gap: a month ends between two stretches of one incident
- month-short: an incident that is long enough, but not the part of it in one month
- report-start: an incident that starts before the first month and runs into it
- report-end: an incident that runs past the last month
- window-end: a valid window that ends on the first minute of an incident
- window-start: a valid window that starts on the last minute of an incident
- window-inside: a valid window inside an incident, with down time on both sides
- window-gap: a valid window that covers a minute between the stretches of an incident
- windows-overlap: two valid windows that overlap
- window-cross: a valid window that runs from one month of the report into the next
- notice-equal: a window announced exactly `notice` hours before
- notice-late: a window announced a minute later than that
- notice-zero: `notice` is 0 and a window is announced at its start
- late-overlap: a window announced too late that overlaps a valid one
- allowance-equal: a month with exactly `allowance` minutes of maintenance
- allowance-over: a month with one minute more
- allowance-zero: `allowance` is 0 and there is maintenance
- allowance-down: an incident in maintenance that is no longer excused
- all-excused: a month without service time
- overall-none: no month has service time
- all-down: a month with an availability of 0
- one-down: a month with a single minute of down time
- february: a report on February, in a leap year or not
- year-turn: a report that runs into the next year
- no-reports: `reports` is empty
- no-windows: `maintenance` is empty
- large: a report on 6 or more months
"""
from datetime import datetime, timedelta

PROBES = ["paris", "tokyo", "lima", "a", "b"]
MONTHS = [(2024, 2), (2023, 2), (2024, 12), (2025, 12), (2024, 1), (2025, 6), (2025, 4)]
MINUTE = timedelta(minutes=1)
WEEK = timedelta(days=7)


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    year, month = rng.choice(MONTHS)
    months = rng.randint(6, 12) if rng.random() < 0.06 else rng.choice([1, 1, 2, 2, 3])
    turns = [datetime(year + (month - 1 + n) // 12, (month - 1 + n) % 12 + 1, 1) for n in range(months + 1)]
    data = {
        "first_month": f"{year}-{month:02}",
        "months": months,
        "reports": [],
        "quorum": rng.choice([1, 2, 2, 3]),
        "join_gap": rng.choice([0, 1, 5, 60]),
        "min_length": rng.choice([0, 1, 2, 10, 30]),
        "maintenance": [],
        "notice": rng.choice([0, 1, 24, 720]),
        "allowance": rng.choice([0, 20, 60, 240]),
    }
    spans = []
    for _ in range(0 if rng.random() < 0.06 else rng.choice([1, 2, 2, 3, 4])):
        spans.append(_trouble(rng, data, turns))
    if rng.random() < 0.06:  # a month that is down from its first minute to its last
        first = rng.randrange(months)
        data["quorum"] = 1
        weeks = _weeks(turns[first], turns[first + 1])
        data["reports"] += [_report("lima", start, end - MINUTE) for start, end in weeks]
    if rng.random() < 0.1:  # a month, or all of them, with nothing but maintenance, or all but a minute
        first = rng.randrange(months)
        last = first + 1 if months > 3 or rng.random() < 0.5 else months
        first = first if last == first + 1 else 0
        weeks = _weeks(turns[first], turns[last])
        data["maintenance"] = [_window(rng, data["notice"], *week, late=0) for week in weeks]
        length = (turns[first + 1] - turns[first]) // MINUTE
        data["allowance"] = rng.choice([50_000, 50_000, length, length - 1])
    elif rng.random() < 0.85:
        for _ in range(rng.choice([1, 1, 2, 3])):
            data["maintenance"].append(_maintenance(rng, data, spans, turns))
        if rng.random() < 0.5:
            data["allowance"] = _allowance(rng, data, turns)
    rng.shuffle(data["reports"])
    rng.shuffle(data["maintenance"])
    return data


def _anchor(rng, turns):
    """A minute at which something starts: often close to the turn of a month."""
    turn = rng.choice(turns)
    if rng.random() < 0.55:
        return turn + rng.choice([-60, -30, -10, -2, -1, -1, 0, 0]) * MINUTE
    return turns[0] + rng.randrange((turns[-1] - turns[0]) // MINUTE) * MINUTE


def _trouble(rng, data, turns):
    """Add reports that make one or more stretches. Returns the first and the last minute."""
    reports, quorum, join_gap, limit = data["reports"], data["quorum"], data["join_gap"], data["min_length"]
    start = first = _anchor(rng, turns)
    probes = rng.sample(PROBES, len(PROBES))
    if quorum > 1 and rng.random() < 0.15:  # one probe reports twice where another one is needed
        end = start + rng.choice([10, 40]) * MINUTE
        for probe in [*probes[: quorum - 1], probes[0]]:
            reports.append(_report(probe, start, end + rng.randint(0, 5) * MINUTE))
        return start, end
    joined = join_gap > 0 and rng.random() < 0.3  # stretches that are too short unless they are joined
    if joined and rng.random() < 0.6:  # a month ends between the first two
        start = first = rng.choice(turns) - (max(1, limit // 2) + rng.randrange(join_gap)) * MINUTE
    for _ in range(rng.choice([2, 3]) if joined else rng.choice([1, 1, 2, 2, 3])):
        length = max(1, rng.choice([1, limit - 1, limit, limit, limit + 1, rng.randint(2, 90)]))
        if joined:
            length = max(1, limit // 2)
        end = start + (length - 1) * MINUTE
        # The first probe comes last and the second one leaves first; the others see more.
        reports.append(_report(probes[0], start, end + (rng.randint(0, 40) * MINUTE if quorum > 1 else 0 * MINUTE)))
        for probe in probes[1:quorum]:
            reports.append(_report(probe, start - rng.randint(0, 40) * MINUTE, end))
        last = end
        gap = join_gap if joined else rng.choice([0, join_gap, join_gap, join_gap + 1, 1])
        start = end + (gap + 1) * MINUTE
        probes = rng.sample(PROBES, len(PROBES))
    return first, last


def _maintenance(rng, data, spans, turns):
    """A window that has something to do with an incident, another window or the turn of a month."""
    length = rng.choice([1, 10, 60, 240]) * MINUTE
    kind = rng.random()
    if data["maintenance"] and kind < 0.35:
        start = _time(data["maintenance"][-1]["start"]) + rng.choice([-5, 0, 5]) * MINUTE
    elif spans and kind < 0.85:
        first, last = rng.choice(spans)
        start = rng.choice([first - length, last, first, first + MINUTE, first - length / 2 // MINUTE * MINUTE])
    else:
        start = rng.choice(turns) - rng.choice([length, length / 2 // MINUTE * MINUTE, 0 * MINUTE])
    return _window(rng, data["notice"], start, start + length, late=rng.choice([0, 0, 0, -1, -600, 1]))


def _allowance(rng, data, turns):
    """The minutes of maintenance in one of the months, or one fewer."""
    first = rng.randrange(len(turns) - 1)
    covered = set()
    for window in data["maintenance"]:
        start, end = _time(window["start"]), _time(window["end"])
        if start - _time(window["announced"]) >= timedelta(hours=data["notice"]):
            covered.update(start + n * MINUTE for n in range((end - start) // MINUTE))
    minutes = sum(turns[first] <= minute < turns[first + 1] for minute in covered)
    return max(0, minutes - rng.choice([0, 1, 1]))


def _weeks(start, end):
    """The time from `start` to `end`, cut into pieces of at most a week."""
    pieces = []
    while start < end:
        pieces.append((start, min(start + WEEK, end)))
        start += WEEK
    return pieces


def _report(probe, start, end):
    return {"probe": probe, "start": _text(start), "end": _text(end)}


def _window(rng, notice, start, end, late):
    """A window announced `late` minutes after the last moment that is in time, but not after its start."""
    announced = min(start, start - timedelta(hours=notice) + late * MINUTE)
    return {"start": _text(start), "end": _text(end), "announced": _text(announced)}


def _text(time):
    return time.strftime("%Y-%m-%d %H:%M")


def _time(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M")
