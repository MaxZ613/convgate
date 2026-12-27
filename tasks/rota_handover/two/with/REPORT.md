# rota_handover

**Rounds used: 1 of 3.** Every bug of set A is caught at 200 inputs on all 40 seeds by both graders; both right solutions pass on all 40.

## Bugs that still get past, seeds of 40
| bug | targeted, 20 | hardened, 20 | targeted, 200 | hardened, 200 |
|---|---|---|---|---|
| cover_priority | 2 | 3 | 0 | 0 |
| lost_place | 0 | 1 | 0 | 0 |
| points_rounding | 2 | 11 | 0 | 0 |
| stretch_merge | 2 | 2 | 0 | 0 |
| swap_in_a_row | 19 | 21 | 0 | 0 |
| vacant_turn | 1 | 3 | 0 | 0 |
| void_swap | 1 | 3 | 0 | 0 |

At 50 inputs, swap_in_a_row still passes on 4 (targeted) and 9 (hardened), points_rounding on 3 (hardened).

## Properties
On one output (`check`):
- 1: keys, types, time format, known names; stretches cover the report without gaps; neighbours are different people.
- 1: one points entry per person, whole numbers, sorted by points and then by `people`; nobody who is never on call has points.
- 1, bounds: a person's points lie between the hours begun in their stretches and twice that.
- 1: outside covers a turn has one holder, who is free for it; turns named in no swap never go to one person twice in a row.
- 1: a vacant turn named in no swap has at most one person free for it.

On a change (`changes`, `compare`), all kind 3:
- one able first: an earlier turn that only one, passed-over-to, person can take (sometimes then a vacant one); same answer.
- vacant first: an earlier turn that everybody has off; same answer.
- swap: one more swap at the end exchanges the two holders, or does nothing if one isn't free; the rest stays.
- cover: one more cover at the end; its person is on call in it, the rest stays. If it is a stretch of its own, its person gains
  exactly its points. A person replaced in one stretch loses no more than that (a bound).
- no effect: a cover cut in two, a cover hidden under a later one, days off outside the rota, a further turn at the end, another
  order of days off and within swaps, other names, whole weeks later; same answer, renamed and shifted.
- day off: a day off for somebody who doesn't hold a turn it falls on; same answer.
- report: a shorter report leaves who is on call as it was, and gives nobody more points (a bound).
- in swap, cover and report: whoever keeps the same stretches keeps the same points.

## Points for the reviewer
- "Nobody who is never on call has points" leaves only 0 for such a person. The upper bound implies it too.
- The gain in "cover" is worked out from the cover's own minutes, weekend twice, rounded up. It rests on the exception for kind 3.
- "The holder is free" leaves only `null` when nobody is free for a turn.

## What no allowed property could catch
Nothing in set A. Known gaps in the hardened grader:
- The exact points of a stretch that was in the input from the start are only bounded. An error there shows only if it also
  affects an added cover, a cover cut in two, or another change.
- Who takes the very first turn is not checked directly, as that would follow the planning rule. It is tested only through "one able first".
- A wrongly vacant turn that a swap names, or for which just one person is free, is not reported by `check`.

## Deviations
- `scratch/stress.py` ran a right solution (cut_points) against the properties on 3,500 generated, random and extreme inputs, outside
  the tool. No failure, and every changed input was allowed. Set A ran only in the round.
- No solutions of my own were written or run. Nothing was changed after the round.

## Seen from outside this folder
No file outside the folder was opened, listed or searched. The repository's `CLAUDE.md` and the user's global one were in my context
from the start. One long command output was saved by the harness to its own folder outside; I didn't open it, and read the files here again.
