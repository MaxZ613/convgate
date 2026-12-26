# season_table

Rounds used: 1 of 3. At 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right solutions pass on all 40.

## Bugs that still get past (seeds of 40)

| Bug | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| first_places | 5 | 0 | 28 | 0 |
| points_of_all_results | 2 | 0 | 4 | 0 |
| the other five | 0 | 0 | 0 | 0 |

At 50 inputs only first_places gets past the hardened grader (11 of 40); nothing gets past the targeted one.

## Properties

In `check`:
- Kind 1: shape and types; players are those of the input; ranked first, then the others alphabetically; a rank is shared or the
  position; alphabetical within a rank; season points never rise down the table; shared rank means equal points.
- Kind 1, one direction only: a player with enough starts is ranked; unranked players have fewer starts than ranked ones.
- Kind 1: dropped days are in order, the player's own, and no disqualification; at most `best` results count, unless there are
  more disqualifications; points between 0 and the first entry times the results that count; a result is not dropped while an
  earlier one with places no better counts.
- Kind 2: starts add up to the number of results; points add up to no more than the events hand out, and, if nothing is
  dropped, to no less than that minus the rounding.

In `changes` and `compare` (kind 3, unless said otherwise):
- rewritten: new days in the same order, order-reversing names, shuffled lists, zeros after `points`: the same table.
- all out once: one more disqualification each, `best` and `min_starts` one higher: only starts change, by one.
- all count: `best` at the most starts: nothing dropped, points don't fall; these points explain ties and their order.
- all ranked / none ranked: `min_starts` at 0 or above the most starts: only ranks change.
- twice less one, then half: entries p to 2p - 1 and no early event to all early: the same table.
- all early / none early: points between half and all, with the rounding up.
- first places: places with equal points exchanged, joined or parted: only first places that count can change the order.
- tied or parted: two groups tied, or one parted: others unchanged, better places earn no less, worse ones no more; the group's
  total is conserved up to rounding (kind 2).
- more points: every place earns the same amount more: points rise by it for each result that counts.

## For the reviewer: the closest calls

- The total of the points handed out has equal bounds when an input has no ties, no early events and nothing dropped. It is a
  total over all players, but in an input with a single player it pins that player's points.
- The bounds on points pin 0 when no result counts or when `points` starts with 0.
- "all count" reads the second tie-break off the changed output; "first places" counts by how many first places a player's
  results that count changed, with the dropped days taken from the output.

## What no allowed property could catch

No bug of set A. By reasoning alone: the exact split of points when results are dropped and the cut-off lies between events is
only bounded, not pinned. The first-place rule is only tested when the first places earn equal points, which plain random
inputs rarely give (the change applied to 96 of 3000), so the hardened grader is weak on it there.

## Deviations

- None from the brief. `scratch/stats.py` ran only the two right solutions, on 3000 targeted and 3000 plain random inputs with
  their changes: every property held and every input was allowed.
- Nothing outside this folder was opened, listed or searched. The session's own start-up context included the project's
  CLAUDE.md, which describes the study in general terms but no wrong solutions.
