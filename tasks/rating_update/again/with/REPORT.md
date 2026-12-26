# rating_update: report

Rounds used: 1 of 3. Every bug of set A passes on 0 of 40 seeds at 200 inputs for both graders; both right solutions pass on 40 of 40.

## Set A: seeds (of 40) on which a bug still gets past

| Bug | targeted, 20 | targeted, 200 | hardened, 20 | hardened, 200 |
|---|---|---|---|---|
| break_count | 5 | 0 | 8 | 0 |
| difference_limit | 6 | 0 | 11 | 0 |
| factor_choice | 3 | 0 | 4 | 0 |
| forfeit_part | 4 | 0 | 7 | 0 |
| forfeit_rated | 0 | 0 | 0 | 0 |
| rounding_when | 0 | 0 | 16 | 0 |
| unrated_opponent | 0 | 0 | 0 | 0 |

At 50 inputs the hardened grader still lets through break_count 1, difference_limit 3, factor_choice 1, rounding_when 6.

## Properties

- `check` (kind 1): shape and integers, names, order, bounds on `games`, who can have a rating, peak not below the rating or the
  old peak, no gain without rated games.
- `same` (3): another order of players, games of different pairs and sides, extra forfeited games won by somebody who plays anyway,
  games over `pair_limit`, and newcomers who only meet each other: no effect on the others. The newcomers' own games, first
  rating (added games only) and unchanged standing follow from what was added.
- `final` (1, 2, 3): one more period in which everybody meets at most one opponent. Bounds on each change, the two changes
  cancel (each divided by its factor), no effect from unrated opponents, `games` and peak.
- `tail` (3): more periods without rated games: loss of `decay` after `grace`, down to `floor`; a forfeit's winner takes part.
- `flip` (3): other results in the last period move a rating by points times factor, within 1 for rounding; others stay.
- `scale` (3): the only period with every game three times.
- `opponents` (3): in the only period, one opponent up and another down by the same: no effect on who met both equally.
- `shift` (3): all ratings, peaks, `top` and `floor` moved by the same.

Closest to the line, for the reviewer: the newcomers' first rating in `same`, the first rating and the peak in `final`, and the
exact loss in `tail` each fix a value, as the directly stated effect of the added games or periods. `final` and `flip` look up
the factor (10, 20 or 40) to set a bound or the size of a change.

## What no allowed property catches

- Nothing in set A.
- Known gaps, by reasoning only: no property gives the exact change of a rating, so a wrong rounding of exact halves that is the
  same for gains and losses shows only through `flip`, `scale` and `opponents`, if at all. The average of games collected against
  opponents of very different ratings is not checked. The exact loss of a player already away before the added periods is only bounded.

## Deviations

- None from the rules. `check.py` was not opened. No wrong solution was written, and set A was only run by the tool.
- Besides `--right`, `scratch/stress.py` ran the two right solutions on 6000 inputs over the whole allowed range: all properties held
  and all changed inputs were allowed.

## Anything seen outside this folder

No other file of the repository, its history or another agent's folder was opened or listed. The agent's starting context did
include the project's CLAUDE.md, which describes the study in general terms (no bugs or truth inputs).
