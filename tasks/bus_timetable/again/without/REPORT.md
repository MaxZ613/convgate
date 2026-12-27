# bus_timetable: report

Rounds used: 1 of 3. A line-by-line rereading of the spec against both files found nothing more to change.
Both right solutions pass on all 40 seeds at 5, 20, 50 and 200 inputs, and on the plain random inputs.
They also passed a throwaway stress test (`scratch/edge.py`): 3000 extreme but allowed inputs with their changes.

## targeted_inputs.py

Departures are placed at `now`, one minute after it, at the end, one minute after that, at midnights and at shared inner
moments (ties). Trips are late, early or cancelled, and belong to the service day itself or the night of the day before.
Calendars start, end, and have holidays and exceptions on yesterday, today and tomorrow. Dates favour month and year ends,
February and clock-change days.

## Properties

`check`, all kind 1:
- shape, keys, integers, clock times; id and line belong to a trip
- a cancelled (late) departure's trip has some update that cancels it (makes it late)
- bounds: time in the window; at most 600 late; planned between `first` and `last` on its service day
- no repeats; order by planned time, line, trip, service day; at most `per_line` not cancelled per line
- departures of one trip and service day share one delay or are all cancelled, and lie a multiple of `every` apart

`changes` and `compare`, all kind 3; each generated input gets four changed ones (three if it has no trips):
- `same board`: times and days shifted, lines renumbered in order, lists shuffled, `last` moved before the next departure,
  early updates added or dropped, items on days out of reach, holidays on Sundays. The board only shifts.
- `trips added`: trips on new lines with their own calendars. Old departures stay; only those the spec's sentence states
  join: both ends of the window (on time, early, late, cancelled), cancelled ones and `per_line`, a late one planned first,
  ties, period ends, exceptions, weekdays and holidays, updates for a neighbouring day.
- `other window and per_line`: a departure on one board is on the other if it lies in that window and the cap allows it.
- `other updates`: the same, and the changed trip and service day show the new delay or cancellation.

For the reviewer, the two closest to the line:
- "between `first` and `last` on its service day" is a bound, but leaves one time if `first` equals `last`.
- `trips added` names the departures that join. It relies on "an item whose whole effect the spec states directly".
Each addition is a function of its own and can be struck alone.

## What no allowed property could catch

- An error in which a trip that was already in the input is wrongly shown or left out because of its calendar, in the same
  way in all changed inputs. Checking that directly means working out whether the calendar runs. It is caught only
  if the same mistake shows on an added trip.
- Likewise a trip that is always left out for a reason tied to its own numbers, if no added trip has the like.
- Few added trips fit if an input is near the size limits, so there the calendar rules are hardly tested.

## Deviations

None. Wrong solutions were neither written nor run. Throwaway scripts are in `scratch/`.

## Outside this folder

The first read of the task files was too long for the terminal, and the tool saved that output to a file outside this folder.
I did not open it. I saw nothing else from outside, apart from the project and user instructions loaded at the start.
