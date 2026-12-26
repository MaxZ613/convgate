# rating_update

Rounds used: 1 of 3. The tool counts it as done: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and both
right solutions pass on 40 of 40. Nothing in the two files was changed after the round.

## Bugs that still get past (seeds of 40)

| Bug | targeted, 20 | hardened, 20 | targeted, 200 | hardened, 200 |
|---|---|---|---|---|
| break_count | 2 | 4 | 0 | 0 |
| difference_limit | 1 | 6 | 0 | 0 |
| factor_choice | 0 | 0 | 0 | 0 |
| forfeit_part | 7 | 12 | 0 | 0 |
| forfeit_rated | 0 | 0 | 0 | 0 |
| rounding_when | 1 | 12 | 0 | 0 |
| unrated_opponent | 0 | 0 | 0 | 0 |

At 50 inputs only forfeit_part and rounding_when get past the hardened grader, on 2 seeds each.

## Properties

`check` (one output)
- Kind 1: shape, types, names, order; null only for both rating and peak.
- Kind 1: bounds on `games`, on the rating (most a game can move it, `decay`, `floor`) and on the peak; min_games for a first rating.
- Kind 1: a first rating lies between the lowest and highest worth, and below the highest if they differ (games all in period 1).
- Kind 2: with one period, changes divided by factors add up to 0 within a group of players who met, but for rounding. Two
  players with the same factor change by opposite amounts.

`changes` and `compare` (two changed inputs for each generated one)
- "other results, rearranged", kind 3: new order of players, sides and games of different pairs; forfeits and unrated games added or
  changed; all ratings shifted. No effect but the shift. Some results that no later game depends on are changed too: half a win is
  500 points times the factor, or 400 more worth for a player without a rating.
- "one more period", kind 3: effect on `games`, first ratings, `decay` and `floor`, and peak; none on the rating of who only wins by
  forfeit or meets players without a rating. Kinds 1 and 2: the bounds and the balance above, for the added period.

## Closest to the line, for the reviewer

- The balance uses each player's factor, read from the ratings, peaks and games at the start. It ties players' changes together,
  not one field to a value.
- "One more period" counts missed periods in a row to say whether `decay` is due, and then states its effect exactly.
- The bounds can meet in special inputs: no rated games, or worths that differ by 1.

## What no allowed property here catches

- No bug of set A is left at 200 inputs.
- Rounding of an average is only seen when its worths are close together and all fall in one period. In general it would need the average.
- A wrong limit on rating differences that treats both players alike and stays within the bounds (say 350) keeps the balance. The
  properties would see it only through its effect on bounds, so probably not.
- A mistake in an early period that affects the parent and the changed input alike is seen only through the bounds.

## Deviations and notes

- `scratch/stress.py` ran the two right solutions against the properties on 28,000 inputs: 15,000 from the generator, 8,000 plain random
  ones and 5,000 near the limits of the spec. It found one crash (inputs with one player), fixed before the round. No wrong
  solution was run outside the round, and none was written.
- I read `check.py` while reading the task folder. Nothing in the two files is copied from it or imports it, though the small helper
  that rounds halves away from zero does the same as the one there.
- Nothing outside this folder was opened, listed or searched, apart from running the Python named in the brief.
