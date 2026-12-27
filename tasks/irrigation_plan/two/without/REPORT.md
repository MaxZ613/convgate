# irrigation_plan

Rounds used: 2 of 3. Both right solutions pass both graders on 40 of 40 seeds at every size, and on plain random inputs.
A scratch script also ran the properties against `check.py`'s reference answers on inputs over the whole allowed range
(6,000 inputs and their changes): no right answer rejected in the final version, no changed input disallowed.
After round 2 the rereading found nothing more to change within the allowed kinds.

## Properties in `check`

- Kind 1: shape, keys, integers, day numbers, known names, no zone twice on a day.
- Kind 2: as many `off` days as the input has off days.
- Kind 1: empty lists on days that aren't open; no open day that is an off day or a rain day; at most `rain_delay` days
  stopped after a rain day.
- Kind 1: runs inside the window, starts never go back, start at `open` or at another run's end, at least `min_run` long,
  `max_zones` and `max_flow` kept; a lower bound on the run time; a constant run time where rain can't matter.
- Kind 1: nothing before `first_due` or sooner than `interval` after a watering; a zone put off is listed on the next open day.
- Kind 1, order: `skipped` in the order of `zones`; partial order rules for pairs of zones where the output or input shows
  directly which was due first (first waterings, equal intervals, one put off earlier), then longer first, then `zones`.

## Changes (all kind 3), up to 3 per input

- `moved`: window shifted, names replaced, `off_days` reordered, percent traded against minutes.
- `doubled`: times, rain and flows doubled, with each limit one off the double on its loose side. Same plan at double scale.
- `dry_days`: rain moved off a day without watering, rain days made off days or back, `first_due` moved off a closed day.
- `idle`: an added zone that is always skipped, and one that is always put off. The others keep their plan.
- `rain`: other rain on one day. Next run time changes by `minutes_per_mm` per millimetre, later ones don't.
- `earlier`: days added in front with a watering `interval` days before the old `first_due`. The old days follow unchanged.
- `raised`: looser limits. The first run that differs must need them; nobody waits or is put off if they are out of reach.
- `stopped`: a dry off day added, and earlier rain days removed or a delay day traded for a rain day. Statuses stay.
- `beside`: an added zone over the whole window with its own place and water. The first open day stays the same otherwise.

## What no allowed property catches, or only in part

- That a run starts at the earliest possible minute. Together with the capacity bounds, "it couldn't start a minute earlier"
  is the spec's rule itself, so it was left out. `raised` and `beside` cover it only in part.
- The full order of a day for zones with different intervals: comparing them needs the due days worked out.
- The order inside `put_off` for zones due since the same day: the output doesn't give their run times.
- That a day is open or stopped, as such. It is only bounded and tested through `dry_days` and `stopped`.

## Closest to the line, for the reviewer

- The order rules (kind 1), the lower bound on the run time (kind 1), and in `raised` the two cases with limits out of reach.

## Deviations

None from the brief that I know of. No wrong solutions were written or run. `check.py` was read, and used in `scratch/` only.
Nothing outside this folder was opened, listed or searched. The project's CLAUDE.md files were in my context from the start.
