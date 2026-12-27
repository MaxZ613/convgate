# irrigation_plan

Rounds used: 1 of 3. At 200 inputs every bug of set A passes on 0 of 40 seeds for both graders; both right solutions pass on 40.

## Bugs that still get past (seeds of 40, at 20 / 200 inputs)

| Bug | Targeted | Hardened |
|---|---|---|
| closing_time | 4 / 0 | 9 / 0 |
| overlapping_delays | 5 / 0 | 18 / 0 |
| percent_rounding | 3 / 0 | 4 / 0 |
| rain_on_off_day | 3 / 0 | 15 / 0 |
| shortest_run | 1 / 0 | 17 / 0 |
| skip_as_watering | 0 / 0 | 1 / 0 |
| zone_that_doesnt_fit | 0 / 0 | 0 / 0 |

At 50 inputs the hardened grader still lets through overlapping_delays (4), rain_on_off_day (6) and shortest_run (1).

## Properties

Kind 1, on one output:
- shape, day numbers, known names, a zone listed once a day, empty lists on days that are not open
- no off day is open, only off days are `off`, no day with `rain_limit` is open, no rain stop before the first rain day
- runs lie in the opening time, last at least `min_run`, respect both caps, start in order, and start only when another run ends
- a run that waits had no room at the start of the run before it; a zone put off would not fit after the day's last run
- run time: a bound from below (rounded up, less all rain so far), and a loose one from above (`minutes`, or twice that)
- not before `first_due`, waterings at least `interval` days apart, a zone put off is listed again on the next open day
- the three order rules, for pairs whose order is clear from the output; `skipped` in the order of `zones`

No property is of kind 2. Kind 3, on a changed input (up to 4 of the 8 per generated input):
- storm: one more rain day; its delay, and no other day's status changes
- off day: one more off day; it moves a running delay by one day, and changes nothing else on a rain day
- extra zones: one that never fits, one always too short, one due after the period; the others' plan stays the same
- rain: a few mm more or less; the waiting zones' runs change by `minutes_per_mm` each, until they are watered
- min_run: only decides which run times are skipped
- close: later; the first run that is new on a day ends after the old closing time
- reorder: another order of `zones` only decides between equal run times
- disguise: new names, shifted times, scaled flows, the same percentage written differently, unneeded places

For the reviewer, the ones closest to the line:
- "storm", "off day" and "extra zones" compare with exact days. I count them as kind 3, whole effect stated by the spec.
- The lower bound on the run time is tight for covered zones. The upper bound is deliberately loose, so the two don't pin it,
  except at a `percent` of exactly 100 when no rain counts (covered, or none so far). There they do pin it.
- The start-time facts together leave one possible start in many cases, for instance `open` for a day's first run.
- The order facts are each one-way, but together they fix the order of many pairs.

## What no allowed property could catch

Nothing in set A. Not fully covered, because it would mean working the answer out: when a zone is next due after an ordinary
watering (being late is only seen on the added zones and on zones put off), a run time a minute too long (seen only at a
setting of 100 or less, if it exceeds `minutes`, or if a change exposes it), and a wait that ends at a later run's end than needed.

## Deviations and outside view

- `scratch/wild.py` ran the two right solutions (no wrong ones) on 3000 allowed inputs, 2000 of them extreme, and their
  changes. All properties held and all changed inputs were allowed.
- I opened, listed and searched nothing outside this folder. My session's own context included the repository's CLAUDE.md,
  which describes the experiment in general. One tool output was too long and the harness saved it outside the folder; I did
  not open that copy, but read the files again here.
- The two files have not been changed since round 1.
