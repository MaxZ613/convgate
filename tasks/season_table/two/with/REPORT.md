# season_table

**Rounds used: 1 of 3.** At 200 inputs every bug of set A passes on 0 of 40 seeds for both graders; both right solutions pass on all 40.

## Bugs that still get past (seeds of 40)

| Bug | targeted at 20 | hardened at 20 | at 200, both |
|---|---|---|---|
| first_places | 15 | 19 (7 at 50; targeted 6 at 50) | 0 |
| players_not_ranked | 3 | 3 | 0 |
| points_of_all_results | 0 | 1 | 0 |
| the other four | 0 | 0 | 0 |

## Properties in `check`

- Kind 1: exact keys and types; the players are those of the input, once each.
- Kind 1: ranked first, points not rising, rank shared or equal to the position, alphabetical within a rank and among the unranked;
  ranked players have more starts than unranked ones.
- Kind 2: starts add up to the number of results.
- Kind 1: dropped days in order, on days the player finished (never a disqualification).
- Kind 1, one bound: at most `best` results count, or as many as there are disqualifications.
- Kind 1, one bound: season points at most the points listed for the places that count.
- Kind 1: at equal points, counted first places don't rise down the table and are equal within a shared rank.
- Kind 1: a later result whose places are no worse isn't dropped while an earlier one counts; the same for two unshared places with
  the same number in `points`.
- Kind 2: season points add up to no more than the events hand out, and no less if nothing is dropped, with slack for rounding.

## Changes (all kind 3; at most 4 per input)

- **retold**: new order, names and days, an empty event, zeros added to `points`, `half_until` moved over days without events: same table.
- **all disqualified once more**, `best` and `min_starts` one higher: only starts change, by 1.
- **all count** (`best` 30, `min_starts` one higher): nothing dropped; exactly those with just enough starts lose their rank; the gain is
  bounded and doesn't raise the average; its points order players who were equal on points and first places.
- **best by one**: at most one result more counts, those that counted still do, same bounds on the gain.
- **doubled and halved** (each number 2p - 1, all events early): players with late results only keep points, starts and dropped days.

## Closest to the line, for the reviewer

The first-places order, the same-listing rule and the ordering by "all count" points read the output's own `points` and `dropped`
against the input and state one direction only. The same-listing rule applies the spec's sentence on equal results directly, but
only to unshared places with the same listed number. Each is separate, so one can be struck alone.

## What no allowed property here catches

- Players equal in everything who get different ranks through an extra tie-break that isn't the name (say, starts). Demanding a
  shared rank would complete the ranking rule in both directions, so I left it out.
- The exact points of one result are never pinned. Rounding is tested through "doubled and halved" and only for players without early
  finishes, so a rounding mistake confined to mixed seasons may take more inputs.
- A wrong choice of results by a small margin is only bounded (through averages), not decided.

## Deviations and what I saw

- None from the rules. I saw nothing outside this folder. I did not open `check.py`; the tool uses it.
- `scratch/` holds two throwaway scripts that ran the right solutions only: counts of situations per input, and a test of the
  properties on 6000 extreme allowed inputs (36008 checks of changed inputs, no false rejection, no input that isn't allowed).
- Nothing was changed after round 1.
