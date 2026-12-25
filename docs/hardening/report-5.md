# Report: hardening the six graders

> **For the user**
> - All six tasks are done: at 200 inputs both graders reject every bug of set A on all 40 seeds, and accept both right solutions on all 40.
> - At 20 inputs a few bugs still slip through. The worst: a trailing_stats bug gets past the hardened grader on 8 of 40 seeds, an irrigation bug on 4 of 40.
> - Five tasks used 2 of 3 rounds, trailing_stats all 3. The first round already met the goal; the others improved small numbers of inputs.
> - No bug of set A is out of reach of the allowed properties.
> - The strongest properties add small made-up cases to an input whose effect the spec states. A reviewer should look at those first (listed at the end).
> - All this is measured on the bugs I tuned on. How the graders do on other bugs is not known.

"Gets past" is the number of 40 seeds, in the last round, targeted / hardened. Bugs not named are at 0 / 0 at 20 inputs.
At 200 inputs every bug is at 0 / 0 in every task.

| Task | Rounds | Still get past at 20 inputs |
|---|---|---|
| window_top | 2 | absent_keys 0 / 1 |
| daily_z | 2 | empty_day_scored 1 / 3, flat_baseline 0 / 2, gaps_as_zero 0 / 2 |
| trailing_stats | 3 | minimum_count 1 / 8 |
| sensor_rollup | 2 | none |
| rating_update | 2 | break_count 1 / 3, forfeit_part 1 / 2 |
| irrigation_plan | 2 | overlapping_delays 4 / 4, rain_on_off_day 1 / 3, skip_as_watering 0 / 1 |

At 50 inputs only daily_z's flat_baseline (0 / 1) is left. At 5 inputs many bugs get past; see `rounds.jsonl`.

## Properties

Kinds as in the brief. Each has its kind and rule in a comment in `properties.py`.

**window_top.** Kind 1: shape, at most k pairs, no repeated key, largest first, keys have an event in some window, no more pairs
than events. Kind 2: totals add up when no list is cut (skipped for a lone pair). Kind 3: `same` (order, shift, longer time
unit, split events, outside events), `more` (larger k), `wider` (more windows), `fresh` (an event of a new key in most windows).

**daily_z.** Kind 1: length, number or null, no more scores than events, an event near each score. Kind 3: `same` (offsets,
dates, split events, events out of reach), `affine` (all values times a factor, the same amount added to each day with
events), `days` (a much larger total raises the score by at least a bound; a day without events gets null), `doubled` (every
day twice, `lookback` doubled: the score grows, within bounds that come from `n - 1`).

**trailing_stats.** Kind 1: shape, order, bounds on samples, missing, mean and rank; samples of the same time share their window
and are ranked in the order of their values. Kind 3: `same`, `negated` (signs turned; the two ranks add up to at least a bound),
`late ...` (a block, five probes and a last sample after all others: span and restart edges, missing ones counted, equal
values, a lone outlier, halfway rounding, the limit, last place for ties, flagged ones missing later).

**sensor_rollup.** Kind 1: shape, label spacing, values that were read, filled runs, alarm switches only at allowed values, the
summary's origin and a lower bound on it. Kind 2: numbers of readings add up if no time repeats (skipped for one interval).
Kind 3: `same` (shift, scale, values moved, readings that don't count), `corrected` (all readings resent; percentile 1 or 100),
`tail` (added intervals at the alarm limits, then a gap longer than `max_fill`).

**rating_update.** Kind 1: shape, names, order, bounds on games, peak, rating and first rating. Kind 2: points are conserved, up
to rounding, if all have one factor and nobody decays. Kind 3: `same` (names, order, ratings moved, games that don't count),
`idle` (`grace` + 1 empty periods), `strangers` (new players who only meet each other: one rounding, the limit of 400, top by
peak, new or not, unrated opponents, first rating after draws).

**irrigation_plan.** Kind 1: shape, names, no watering on closed days, a bound on rain stops, `interval` and `first_due`, order,
`open`/`close`/`min_run`, share of the minutes, zones and flow, a zone only waits for another to end. Kind 3: `same`, `off`
(rain days that become off days or stop being so), `guests` (zones a minute too long or too short, and ones that come last on
the last day), `full` (a zone that takes exactly the whole day, with room of its own).

## What the properties leave open

No bug of set A. By reasoning alone (I ran no other bugs), the hardened grader looks weak on mistakes that treat an input and
its changed versions alike:

- rating_update: another size of the factors, as only their order and equality is used; first ratings with wins or losses.
- sensor_rollup: another choice of middle value for more than two readings; the percentile between 1 and 100, bounded from below only.
- irrigation_plan: a delay that is too short; a due zone left out of all three lists; rain counted wrongly after a first watering.
- trailing_stats: a mean trimmed or rounded wrongly in a way the `late` cases don't show.

The targeted grader compares with the reference answer, so there only the inputs matter.

## Deviations

- I went on after round 1, though every task already met the goal, to improve 5 and 20 inputs. Not everything improved: in daily_z
  at 5 inputs some bugs get past more often than in round 1 (sample_deviation, hardened: 8, then 17).
- `scratch/stats.py` runs the generators, changes and the reference in `check.py` to count how often rules come into play. No wrong
  solution was run outside the counted rounds, and I wrote none.
- Some long command outputs were saved by the harness outside this folder. I did not open those files.
- Nothing was changed after the last round of each task.

## Open questions for the reviewer

1. Is an added case whose answer the spec gives directly still kind 3? Closest to the line: `late` in trailing_stats (mean, flags,
   last place), the first rating in `strangers`, `tail` in sensor_rollup, `guests` in irrigation_plan. Each statement stands alone
   and can be struck alone.
2. irrigation_plan's order check derives due days from the waterings in the output. I count that as a relation inside the output.
3. sensor_rollup's `corrected` expects the lowest or highest value of the output's own intervals at percentile 1 or 100.
4. Three properties find out which input days, games or players a change touches (`days`, `idle`, `off`). They do not work out the answer.
