# season_table

Rounds used: 1 of 3. The spec was reread against both files before the round. A rereading after it found nothing to
change. Both right solutions pass on all 40 seeds, for both graders. They also passed 8,000 further inputs (targeted, plain
random, and extreme ones: empty, 30 x 30, first and last allowed days, all disqualified, all zero points) with all changes.
There were no wrong solutions in the folder, so no catch rate is known.

## Properties on one output (`check`)

- Kind 1: shape, keys, types, one entry per player.
- Kind 1: dropped days are sorted, not repeated, the player's own, never a disqualification.
- Kind 1: nothing is dropped unless `best` results still count; points between 0 and (counted finishes) x (first place).
- Kind 1: a later result whose places are all listed with at least as much is not dropped while the earlier one counts.
- Kind 1: ranked first, unranked alphabetical, no rank below `min_starts`, ranks run 1, 2, 2, 4, points descend, players
  who share a rank have equal points and are alphabetical.
- Kind 2: starts add up to the number of results; season points add up to the points handed out, as bounds with
  allowance for rounding and for dropped results.

## Changes (`changes`, `compare`), three per input at most

- `add` (3): new last places, disqualifications, a new event (often on the cut-off day, with a tie for first), and a new order
  among equally paid first places. Others keep their results; the effect on each player who got a result is checked.
  It sometimes splits two players with equal seasons: one gains a first place, the other a new result low in the list.
- `cutoff` (3): the cut-off day passes one event. Only that event's finishers change, by half their points.
- `tie` (3, sum is 2): two neighbouring groups become one tie.
- `best` (3): `best` + 1 or 30. The right number of dropped results count again, none better than those before. With 30, players
  who shared a rank have equal points.
- `same` (3): new names and days in the same order, shuffling, an empty event, zeros at the end of `points`, another order of
  equally paid lower places, `min_starts` moved by 1.
- After every change (3): players who shared a rank are ordered by what the change gave them (points, first places, all
  points); one ahead stays ahead if it gained no less.

## For the reviewer: closest to the line

- `_worth` works out the points of a single *added* result (tie share, half), used only for how much a player gains.
- `_firsts` counts first places among counted results, used only as a difference between the two outputs.
- `cutoff` gives the exact loss for an untied finisher with nothing dropped.

## What no allowed property catches directly

- A wrong rank order between two players who never shared a rank, when points descend. It shows only through a change.
- A dropped result that should count because it is better but earlier. It shows only through bounds and changes.
- Wrong points for a player with many dropped results, if the totals still fit. Only bounds apply there.

## Deviations

- `check.py` was not opened. The right solutions were also run by my own script in `scratch/`.
- A `python` command in one step hit the Windows Store shortcut and did nothing; the brief's Python was used instead.
- No wrong solutions were written, generated or run. Nothing outside this folder was opened, listed or searched.
