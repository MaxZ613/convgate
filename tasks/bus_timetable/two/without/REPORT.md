# bus_timetable

Rounds used: 1 of 3. Both right solutions pass on all 40 seeds at 5, 20, 50 and 200 inputs, with both graders. A last
rereading of the spec against the two files found nothing more to change.

## Inputs

`targeted_inputs.py`: 6 to 11 trips, `now` mostly near midnight, departures placed at `now`, one minute after it, at the end of
the board and one after it, holidays, exceptions and period ends on the days around `now`, ties, trips longer than a day,
delays up to 600. Each input gets up to 4 changed ones: `same`, `moved` and two of the other six.

## Properties in `check` (all kind 1)

- shape, types and formats
- trip and line occur in the input
- the departure lies within the time of the board
- expected 0 to 600 minutes after planned
- planned between `first` and `last` of its service day
- departures of one trip and service day are equally late, or all cancelled
- departures of a trip are at least `every` apart
- board order, no repeats
- at most `per_line` per line that are not cancelled

## Changes (all kind 3)

- `same`, no effect: other far days, weekdays, holidays and periods that don't matter, early or no update, `last` between two
  departures, `every` of a single departure, a trip that never runs, list order
- `moved`: timetable and `now` shifted by minutes (often over midnight) and by whole weeks
- `per_line`: the shorter list of a line starts the longer one
- `window`: a board inside the first one's time
- `cancelled`: departures that were not late turn to null and free their places
- `exception`: some calendars run, or don't, on one day
- `later`: planned earlier and late by as much more
- `split`: one trip becomes two that follow each other

## What no allowed property catches directly

- A single board that lacks a departure, or shows one of a day on which the calendar doesn't run, looks right by itself. Such
  mistakes are seen only through a change that disturbs them. One that stays the same under all eight changes gets through.
- That `expected` is planned plus the delay in the update is not checked, since that would work the field out. An error in
  the delay that is the same for all departures of a trip and day, and under `later` too, gets through.

## To judge in review

- `same` works out, for each day near `now`, whether a calendar has the weekday and whether the period includes the day,
  one rule at a time, to know what can change without effect. It never combines them into whether the calendar runs.
- `window` picks its ends among moments of the timetable (planned plus delay). The property holds for any ends.

## Deviations

- None from the brief. No wrong solutions were written or run. In `scratch/`, two scripts run the reference answer of
  `check.py` against the properties: `stats.py`, and `extreme.py` with inputs at the size limits. No failures in either.
- Nothing outside this folder was opened, listed or searched.
