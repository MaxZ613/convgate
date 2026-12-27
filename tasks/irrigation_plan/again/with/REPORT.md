# irrigation_plan

**Rounds used: 1 of 3. Done:** at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right solutions pass on
all 40 at every size.

## Set A: passes on how many of 40 seeds

| Bug | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| closing_time | 13 | 0 | 19 | 0 |
| overlapping_delays | 7 | 0 | 18 | 0 |
| percent_rounding | 0 | 0 | 0 | 0 |
| rain_on_off_day | 2 | 0 | 8 | 0 |
| shortest_run | 5 | 0 | 6 | 0 |
| skip_as_watering | 1 | 0 | 1 | 0 |
| zone_that_doesnt_fit | 0 | 0 | 2 | 0 |

## Properties

In `check`:
- Kind 1: shape, keys, types, known names, one place per zone and day, empty lists on days that aren't open.
- Kind 1: `off` only on off days; never `open` on an off day or rain day; at most `1 + rain_delay` stopped days per rain day.
- Kind 1: runs within the window, at least `min_run`, at most the zone's `minutes` (twice that above 100 percent); starts never go
  back; a later start is the end of an earlier run; `max_zones` and `max_flow` hold.
- Kind 1: on a day without runs, a zone that is put off is too long for the window.
- Kind 1: no zone before `first_due` or within its interval; a zone put off is listed again on the next open day.
- Kind 1: order of `skipped`; zones waiting longer first; earlier `first_due` first; equal due day: longer first, then as in `zones`.
- Kind 1: a covered zone's runs are equally long; run lengths of a zone differ by multiples of `minutes_per_mm`.
- Kind 2: all minutes taken off a zone's runs so far are at most `minutes_per_mm` times all the rain so far.

By changed inputs, all kind 3, up to 4 per input: units doubled and zones renamed; percent written out; never-running zones added;
off day added; dry off day inserted; rain day added before a rain day; delay one longer; rain moved to or from a day without
watering; limits lifted; `close` later; `min_run` lower; a zone moved to the front and made longer.

For the reviewer, the closest calls: the two changes that write out the percentage round it up in order to build the changed input
(no output field is worked out), and the order properties for zones due since the same day.

## What no allowed property here catches

- No bug of set A is left.
- By thought only, not tried: rain forgotten when a zone is put off is probably not caught by the hardened grader. An interval counted
  wrongly in the late direction is only caught through an added zone with interval 1 or an added off day.
- Two bounds that would together pin a field were left out: the exact upper bound of a run, and that a covered zone was skipped wrongly.

## Checks and deviations

- Before the round, the right solutions rejected two properties of mine (lower `min_run`; an added long zone that was shorter than
  `min_run`). Both were my mistakes and are fixed. After that: no rejection and no disallowed input on 12,000 generated inputs and their
  changes (3,000 targeted, 3,000 plain random, 6,000 with extreme values), run with one right solution.
- One command of mine hung for 10 minutes waiting for input; I stopped it. It had changed nothing.
- No wrong solutions written or run. Set A ran only in the round. The files are unchanged since the round.
- Nothing seen outside this folder. Throwaway scripts are in `scratch/`.
