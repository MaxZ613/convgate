# irrigation_plan

Rounds used: 1 of 3. A line-by-line rereading of the spec after it found nothing to change.
Right solutions: both pass on 40 of 40 seeds at 5, 20, 50 and 200 inputs, in both graders. In a scratch script one of them
(`minute_table`) also passed every property on 1500 targeted, 1500 plain random and 3000 extreme inputs (sizes at the
limits of the spec), and every changed input was allowed. No wrong solution was written or run.

## Properties in `check`

| Property | Kind |
|---|---|
| Shape, keys, integers, day numbers, known names, one turn per zone and day | 1 |
| Lists empty on days that aren't open; no zones on off days; `rain` never on an off day; `off` only on off days; no `rain` before the first rain day | 1 |
| Runs within `open` and `close`; starts in order; a later run starts with the one before it or when another ends; at most `max_zones` and `max_flow` | 1 |
| Run at least `min_run`; upper bound for uncovered zones, lower bound for covered ones; a long enough covered zone is never skipped; run time constant where rain takes nothing | 1 |
| No turn before `first_due` or within `interval` days of a watering | 1 |
| A zone put off has a turn on the next open day | 2 |
| `skipped` in the order of `zones`; order of turns for zones never watered, or last watered on the same day; zones with the same settings | 1 |

## Changes (all kind 3, up to 4 per input: the first always, one from each of the three other groups)

- `drizzle`: other rain amounts, same rain days. Run times differ by `minutes_per_mm` per millimetre since the last watering.
- `soak`, `extra_off_day`, `rain_day_off`, `dry_before`: a new rain day, a dry off day put in, a rain day made an off day or
  no longer one, no rain before a rain day.
- `close_earlier`, `fewer_zones`, `less_flow`, `longer_min_run`: a tighter limit has no effect until a plan breaks it.
- `idle_zones`: added zones that are always put off or always skipped. `all_day_zone`: an added zone that fills the opening
  time in a place of its own. `new_interval`: another interval for one zone. `relabel`: names, water unit, opening time and
  order of `off_days`.

## What no allowed property catches, or only partly

- Order of two zones last watered on different days, or one watered and one not: needs their due days worked out, so it is
  not checked directly.
- Order within `put_off` between zones due since the same day: their run times aren't in the output.
- A start that is too late, but at the end of another run: showing that an earlier minute was free pins the start. Only
  `all_day_zone` (first open day) and the tighter limits see some of it.
- A first run of the day that starts after `open`: saying so pins the value, so it is left out.
- An uncovered zone whose run is too short by the same amount every time: a lower bound would pin it on dry days.
- A due zone missing from all three lists: only seen after a put-off, or through `new_interval` and `idle_zones`.

## Closest to the line, for the reviewer

- `idle_zones` states on which days the added zones are put off or skipped, and `new_interval` the next turn of the changed zone.
- The order property compares `first_due` or `interval` of two zones; it never works out a due day.

## Deviations

None. Nothing outside this folder was opened, listed or searched; only the Python named in the brief was run.
Throwaway script: `scratch/stats.py`.
