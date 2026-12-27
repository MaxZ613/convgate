# rota_handover

Rounds used: 1 of 3. At 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both right solutions
pass on 40 of 40. Nothing was changed after the round.

## Bugs that still get past (seeds of 40)

| bug | targeted, 20 | hardened, 20 | targeted, 200 | hardened, 200 |
|---|---|---|---|---|
| cover_priority | 1 | 3 | 0 | 0 |
| lost_place | 3 | 7 | 0 | 0 |
| points_rounding | 2 | 22 | 0 | 0 |
| stretch_merge | 1 | 1 | 0 | 0 |
| swap_in_a_row | 13 | 23 | 0 | 0 |
| vacant_turn | 0 | 0 | 0 | 0 |
| void_swap | 5 | 8 | 0 | 0 |

At 50 inputs the hardened grader still misses points_rounding on 9 seeds, swap_in_a_row on 14 and lost_place on 1.

## Properties

One output (`check`):
- kind 1: keys and types; names from `people`; everyone once in points; order of points and ties
- kind 2: the stretches cover the report without gaps or overlaps
- kind 1: neighbouring stretches differ; the person changes only at an edge of a turn or cover
- kind 1: somebody is on call during a cover; nobody has a turn that touches their day off, outside their own covers
- kind 1: one holder per turn outside covers; without swaps, nobody has two turns in a row
- kind 1: points are at least the number of stretches and of hours, at most two per hour plus less than one per stretch

Changed inputs (`changes`, `compare`), all kind 3:
- `same`: order of days off and of a swap's pair, extra turns at the end, days off outside the rota, covers outside the report
  or under a later cover: no effect
- `moved`: other names and whole weeks
- `late_start`: vacant turns in front of the first one: no effect
- `reordered`: another order of `people`, put right by turns in front that only one person each can take: no effect
- `tail`: turns at the end that one person is free for: they have every other one, and earlier turns stay
- `cover`: one more cover, last in the list, holds; a separate new stretch earns points of its own
- `swap`: one more swap, last in the list, exchanges two turns or is void
- `day_off`: one more day off has no effect on turns of others or on earlier turns; who is passed over gets the next turn
- `trim`: a shorter report cuts the stretches; the points lost fit the minutes cut off
- same stretches, same points (used with tail, cover, swap, day_off and trim)

For the reviewer, the ones nearest the line: `swap` looks up days off to tell an exchange from a void swap; `cover` fixes the
points gained by whole hours on one date. Both speak only of the change, and the spec states the effect.

## What no allowed property could catch

Nothing in set A. The full points of a person are only bounded, not checked, so an error in them shows only through a change.

## Deviations

- None from the brief's limits. `scratch/stress.py` ran one right solution (`cut_points`) on wide and targeted inputs, 2500
  each, to test that the properties hold and the changes are allowed. No wrong solution was run outside the round.
- I read `check.py` (the reference answer), as it is in the folder; nothing is copied or imported from it.

## Outside this folder

I opened nothing outside it. The project's CLAUDE.md was put into my context by the harness; it describes the study in general
and names no bugs of this task.
