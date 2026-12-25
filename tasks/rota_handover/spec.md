# On-call rota

A team shares on-call duty. The function plans who takes which turn, applies the changes the team agreed on, and reports who
was on call during a given time and how many points each person earned with it.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"people": [str, ...],
     "first_day": "YYYY-MM-DD", "handover": "HH:MM", "turn_days": int, "turns": int,
     "days_off": [{"person": str, "date": "YYYY-MM-DD"}, ...],
     "swaps": [[int, int], ...],
     "covers": [{"person": str, "start": "YYYY-MM-DDTHH:MM", "end": "YYYY-MM-DDTHH:MM"}, ...],
     "report": {"start": "YYYY-MM-DDTHH:MM", "end": "YYYY-MM-DDTHH:MM"}}

- `people` holds the names of the team, all different. Every person named elsewhere in the input is in `people`.
- `first_day` is the date on which the first turn begins, `turn_days` the length of a turn in days and `turns` the number of
  turns.
- `days_off` is in no particular order and has no repeats.
- `swaps` holds pairs of different turn numbers. Turns are numbered from 1.
- `covers` may overlap each other, and may lie partly or wholly outside the rota or the reported time.
- `report` lies within the rota: it does not start before the first turn starts or end after the last turn ends.
- Every `start` is earlier than its `end`. `days_off`, `swaps` and `covers` may be empty.
- Sizes: 2 to 12 people, `turns` from 1 to 60, `turn_days` from 1 to 14, at most 200 days off, 20 swaps and 20 covers. Names
  have 1 to 12 characters, all of them letters `a` to `z`. All dates are real calendar dates in the years 2000 to 2099.

All times are local times of the team, whose clocks are never changed: every day has 24 hours. A period of time includes the
minute at which it starts and excludes the minute at which it ends.

## Turns

The first turn starts on `first_day` at the time `handover`. Each turn lasts `turn_days` times 24 hours, and the next one
starts when it ends.

## Planning

The turns are planned in order, with a queue. At first the queue is `people`, in the order given. Each turn goes to the
person nearest the front of the queue who can take it, and that person then moves to the back of the queue. Everybody else
keeps their place, including those who were passed over.

A person can take a turn if both of these hold:

- They are free for it. A day off lasts from 00:00 to 24:00 of its date, and a person is free for a turn if no part of the
  turn falls on one of their days off.
- The turn before it was not planned for them.

If nobody can take a turn, it is vacant and the queue stays as it is.

## Swaps

Swaps are applied after all turns are planned, one after the other in the order of `swaps`. A swap exchanges the people who
have the two turns at that moment. If one of the turns is vacant at that moment, the other person moves to it and leaves
their own turn vacant.

A swap is void, and changes nothing, if it would give somebody a turn for which they are not free. A swap may give somebody
two turns in a row.

## Covers

Covers are applied last. During a cover its person is on call instead of whoever has the turn, also if the turn is vacant and
also on a day off. Where covers overlap, the one that comes later in `covers` holds.

## Stretches

A stretch is a period during which the same person is on call without interruption, or during which nobody is. It runs on
through a change of turn or cover if the person stays the same. Stretches begin and end with the reported time: whatever lies
outside `report` is cut off and plays no part in what follows.

## Points

A person earns one point for each hour of a stretch. Time that falls on a Saturday or a Sunday, by the calendar date, is
counted twice. The points of each stretch are rounded up to a whole number, and a person's points are the sum over their
stretches.

## Output

    {"stretches": [{"start": "YYYY-MM-DDTHH:MM", "end": "YYYY-MM-DDTHH:MM", "person": str or null}, ...],
     "points": [{"person": str, "points": int}, ...]}

- `stretches` covers the whole reported time, earliest first. `person` is `null` if nobody is on call.
- `points` has one entry for everyone in `people`, also for those with 0 points. The most points come first; people with
  equal points are in the order of `people`.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
