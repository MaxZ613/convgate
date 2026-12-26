# utc_days

Rounds used: 1. Rereading the spec against both files after writing them found nothing to change.
The two known right solutions pass on all 40 seeds at 5, 20, 50 and 200 inputs, on both graders. They also passed
`scratch/stress.py`: 1500 inputs each from my generator, from the plain random one, and from one for the limits of the spec
(first and last allowed dates, 0 to 100 events, 400 days, values adding up to nearly 2^53). Every changed input was allowed.

## Inputs

Nearly every input has events one second before and exactly at both ends of the range, with positive and negative offsets; other
midnights; offsets with minutes, below one hour, and of 14 hours; `Z`, `+00:00`, `-00:00`; repeated events; the same month and
day in another year. Ranges have 1 to 400 days and often lie on leap days, 1900, 1970, 2100, year ends or US/EU clock changes.
Each input has up to 4 changes, so 5 inputs are normally one generated input and all its changes.

## Properties

| Where | Property | Kind |
|---|---|---|
| check | list of `[day, total]`, day a real `YYYY-MM-DD`, total an integer | 1 |
| check | as many pairs as days in the range | 1 |
| check | days ascending, no repeats | 1 |
| check | days within `first_day` to `last_day` | 1 |
| check | each total between the sum of the negative and the sum of the positive values | 1 |
| check | totals add up to all values, if every written date is strictly inside the range | 2 |
| added | events written in UTC add their value to the day they name, or nothing if it is outside | 3 |
| rewritten | same moments with other offsets, in another order: same answer | 3 |
| moved | all dates moved by the same days, values times one factor: days move, totals scale | 3 |
| other range | only the range changes: days in both ranges keep their totals | 3 |

For the reviewer to judge:
- Length, order and bounds of the days are each on the list of allowed facts, but together they leave only one possible column
  of days. No total is fixed by them.
- The bounds on a total leave only 0 if all values are 0. With no events the check is skipped.

## What no allowed property could catch

- I know of no misreading of the spec that must stay uncaught. This is from reasoning only: no wrong solution was run.
- The hardened grader compares answers with each other. A mistake that changes both answers in the same way passes that
  comparison, for example one that depends only on the number of events in a way the changes don't alter.
- Mistakes tied to one rare date or offset are caught only if an input happens to have it.

## Deviations

None. Only the right solutions were run, no wrong ones written.

## Outside this folder

I opened, listed and searched nothing outside. The project's and user's CLAUDE.md were in my context from the start; they hold
general rules of the experiment, no solutions, bugs or truth inputs.
