# cohort_retention

Rounds used: 1 of 3. Rereading the spec after it found nothing to change. Both right solutions pass on all 40 seeds at every
size, with both graders. A scratch stress run (1500 targeted, 1500 plain random, 700 extreme allowed inputs: 0 or 200
users, 1000 events, 400 days, years 2001 and 2098, no or 10 types) found no input that isn't allowed and no false alarm;
it used one right solution, `plain_definitions`.

## Properties

On one output (`check`):
- kind 1: shape, keys, whole numbers; one entry per number in `days`, in order
- kind 1: weeks are Sundays, 7 days apart, and the first and last cohort have a user
- kind 1: retained <= observed <= users; observed never rises from one day to a later one
- kind 1: a rate is there if somebody is observed, from 0 to 10000, not above the exact share (upper bound only), and at
  least 25 if somebody is retained
- kind 1: the first week doesn't end before the earliest local date of any activity event (lower bound only)
- kind 2: users in cohorts <= users with an activity event; users + retained <= activity events

On a change (`changes` and `compare`; each input gets "day edges" and 3 of the other 5, where they fit):
- day edges (kind 3): up to three new users in weeks of their own, starting at Sunday 00:00:00, at Saturday 23:59:59 or at
  any moment. A return lies at the beginning of day N, in it, or at its end. Observation ends at the end of day N, or a
  second before or after. Their effect on every week and day is checked, also on empty weeks between.
- until edge (kind 3, on totals): two users whose day N ends at `observed_until` or a second later
- ignored (kind 3): events at or after the end, of other types, later closings, users without activity: no effect
- moved (kind 3): UTC times less some minutes, users' offsets plus the same, whole weeks on, other written offsets and
  order: only the week names move
- shifted (kinds 2 and 3): all times moved, other user offsets: totals per day stay
- repeated (kind 3): every event twice: all observed on day 0 are retained on it, nothing else changes

## What no allowed property could catch

- A rate slightly too low (for instance cut to whole percents, then times 100). The upper bound can't see it, and a tight
  lower bound beside it would pin the rate. The targeted grader sees it.
- The rate of a day on which the only observed users are new ones is only bounded, not fixed.
- A slip that depends on a rare size or date shows only if the inputs happen to have it.

## Points for the reviewer

- "day edges", "until edge" and "repeated" state the effect of the added items only, never the answer for the input itself.
- The upper bound of the rate gives 0 where nobody is retained, because rates aren't negative.

## Deviations

None. No wrong solutions were written or run. Nothing outside this folder was opened, apart from running the named Python.
The project's CLAUDE.md files were in the agent's context from the start, without being opened.
Scratch scripts are in `scratch/`.
