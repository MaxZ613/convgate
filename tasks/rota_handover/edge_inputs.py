"""The edge grader's inputs: the edges spec.md names, written from the spec alone.

Edges:
- one turn; two people
- handover at 00:00 with a day off on the date on which a turn ends, and the same with a later handover
- a day off on the date on which a turn starts, and on the day before it
- a turn nobody can take, also followed by another turn
- a person passed over
- two swaps that share a turn, also the same swap twice
- a swap that would give somebody a turn on a day off; a swap of two turns next to each other
- a swap with a vacant turn, and one of two vacant turns
- overlapping covers, also one inside another
- a cover that starts or ends at a handover; two covers that touch
- a cover by the person who has the turn, on a vacant turn, and on the person's own day off
- a cover wholly outside the reported time, and one that goes beyond it
- the same person on call across a handover
- a report that starts or ends at a handover, inside a turn, or at the edge of a cover; a report of one minute
- a stretch whose points are not whole, and a person with two such stretches
- a stretch across midnight into Saturday, and one out of Sunday
- people with equal points, and with none
"""
from datetime import datetime, timedelta

NAMES = ["mia", "ben", "zoe", "ana", "leo", "eva"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    people = rng.sample(NAMES, rng.choice([2, 2, 3, 3, 4, 5]))
    turn_days, turns = rng.choice([1, 1, 1, 2, 3, 7]), rng.choice([1, 3, 4, 5, 6, 8])
    if rng.random() < 0.06:
        turn_days, turns = 1, rng.randint(20, 40)
    clock = rng.choice([0, 0, 1, 540, 720, 1050, 1439])  # minutes after midnight
    day = datetime(2024, 1, 1) + timedelta(days=rng.choice([57, 362, rng.randint(0, 700), rng.randint(0, 700)]))
    first = day + timedelta(minutes=clock)
    handovers = [first + timedelta(days=turn_days * number) for number in range(turns + 1)]
    off = _days_off(rng, people, handovers)

    swaps = []
    for _ in range(rng.choice([0, 1, 2, 3, 4]) if turns > 1 else 0):
        a, b = rng.sample(range(1, turns + 1), 2)
        if rng.random() < 0.3:
            a = rng.randint(1, turns - 1)
            b = a + 1
        if swaps and rng.random() < 0.4:
            a = rng.choice(swaps[-1])
            b = rng.choice([turn for turn in range(1, turns + 1) if turn != a])
        if swaps and rng.random() < 0.15:
            a, b = swaps[-1]
        swaps.append([a, b] if rng.random() < 0.5 else [b, a])

    covers, marks = [], []  # marks: the starts and ends of covers so far
    for _ in range(rng.choice([0, 1, 2, 3, 4])):
        start = _moment(rng, handovers, marks)
        length = rng.choice([1, 20, 30, 90, 240, 1440, 1440 * turn_days, 2000 * turn_days])
        end = start + timedelta(minutes=length)
        later = [moment for moment in [*handovers, *marks] if moment > start]
        if later and rng.random() < 0.4:
            end = rng.choice(later)
        covers.append((rng.choice(people), start, end))
        marks += [start, end]

    start, end = sorted(rng.choice([
        [handovers[0], handovers[-1]], [handovers[0], handovers[-1]],
        [_moment(rng, handovers, marks), _moment(rng, handovers, marks)],
        [_moment(rng, handovers, marks), _moment(rng, handovers, marks)],
    ]))
    start = min(max(start, handovers[0]), handovers[-1] - timedelta(minutes=1))
    end = min(end, handovers[-1])
    if end <= start:
        end = start + timedelta(minutes=1)
    return {
        "people": people, "first_day": day.date().isoformat(), "handover": first.strftime("%H:%M"),
        "turn_days": turn_days, "turns": turns,
        "days_off": [{"person": person, "date": date} for person, date in off],
        "swaps": swaps,
        "covers": [{"person": person, "start": _text(a), "end": _text(b)} for person, a, b in covers],
        "report": {"start": _text(start), "end": _text(end)},
    }


def _days_off(rng, people, handovers):
    """Days off on the first and last dates of turns, and sometimes for everyone at once."""
    off = set()
    for _ in range(rng.choice([0, 1, 2, 3, 5])):
        date = rng.choice(handovers) + timedelta(days=rng.choice([0, 0, 0, -1, 1]))
        off.add((rng.choice(people), date.date().isoformat()))
    if rng.random() < 0.35:
        date = (rng.choice(handovers[:-1]) + timedelta(days=rng.choice([0, 0, 1]))).date().isoformat()
        off |= {(person, date) for person in people}
    return rng.sample(sorted(off), len(off))


def _moment(rng, handovers, marks):
    """A handover, a midnight, the edge of a cover or some other time, or one just next to these."""
    near = rng.choice(handovers)
    midnight = near.replace(hour=0, minute=0) + timedelta(days=rng.choice([0, 1]))
    inside = near + timedelta(minutes=rng.randint(-1440, 1440))
    moment = rng.choice([near, near, midnight, inside, inside, rng.choice(marks or [near])])
    return moment + timedelta(minutes=rng.choice([0, 0, 0, 0, 0, -1, 1, 30]))


def _text(moment):
    return moment.isoformat(timespec="minutes")
