# cohort_retention

Rounds used: 2 of 3. Right solutions pass both graders on 40 of 40 seeds at every size, in both rounds.
Round 2 changed only a comment. A last rereading of the spec found nothing more to change.
The folder has no wrong solutions, so nothing here measures how many mistakes the grader catches.

## Properties in `check`

- Kind 1: shape and types; `week` is a Sunday; entries follow `days`; 0 <= retained <= observed <= users; observed never
  rises with the day; weeks are consecutive; the first and last cohort have users.
- Kind 1, bounds: weeks lie near the activity; an observed day can be over by `observed_until`; the rate is from 0 to 10000,
  not above the share, at least 50 per user retained, and null only where nobody is observed; a larger share has no lower rate.
- Kind 2, bounds on totals: users in cohorts <= users with an activity event; retained <= activity events minus starts.

## Changed inputs in `changes` and `compare` (all kind 3)

- `same`: times move by whole weeks and only the week names follow. Also: new order, new written offsets, user offsets moved
  against the times, ignored events, users without activity, closing events in place of `observed_until`.
- `more`: users with the same start and no return, so users and observed scale, retained stays and the rate is divided. Two
  users in the first and last second of an earlier week give that week and the empty weeks after it.
- `unobserved`: everyone closes at the end of a day N or a second before; later days become empty, earlier ones stay.
- `filled`: everyone gets a return in the first or last second of a day N; all observed are retained on it, other days stay.

A change is left out where it would break the size, year or 400-day limits.

## What the allowed properties do not catch for certain

- A rate slightly too low for a particular fraction (such as a floating-point error). The exact formula is not allowed as a
  property, so this shows only if dividing the rate or comparing it with another share exposes it.
- A wrong total of users or retained that stays wrong in the same way through all four changes.

## For the reviewer

- `_spans` finds each user's start and end of observation. Only `changes` uses it, to build inputs; no output is compared
  with it.
- The upper bound on the rate leaves only 0 where nobody is retained.
- "Null only where nobody is observed" is one direction of the spec's rule; the other is tested only through changes.

## Deviations

None from the brief. No wrong solution was written or run. `check.py` was read, as part of the task folder, and not copied
or imported. Throwaway scripts are in `scratch/`.

Seen outside this folder: no file was opened, listed or searched. The project's CLAUDE.md files and two chat lines from the
coordinating session were in my starting context; they name the study's setup but show no wrong solutions.
