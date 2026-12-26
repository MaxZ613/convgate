# rating_update

Rounds used: 1 of 3. The rereading just before it left nothing more to change, so I stopped there. Both right solutions
pass at 5, 20, 50 and 200 inputs on all 40 seeds, for both graders, and on the plain random inputs. The tool had no wrong
solutions to try, so how much the grader catches is not measured.

Extra check (`scratch/stress.py`): the properties held for both right solutions, and every changed input was allowed, on
6000 inputs at the limits of the spec, 3000 plain random, 4000 targeted and 300 drawn from the examples.

## Properties of one output (`check`)

- 1: shape, keys, integers, names, order of the list.
- 1: `games` never falls and grows by at most the possible games; fewer than `min_games` without a rating, at least that many
  for a first one; a rating is never lost.
- 1: the peak is not below the rating or the old peak; ratings and peaks move no further than games and decay allow.
- 2: with only rated players, the games added are even in total.
- 2: rating changes divided by the factors add up to 0, but for rounding (only where factors are fixed and nobody decays).

## Changes (`changes` and `compare`), all kind 3 unless marked

- no effect: other order of players and games, sides swapped, games after `pair_limit`, games between two unrated players,
  forfeits, an added unrated player in the last period; and a shift of all ratings, `top` and `floor`.
- results: other results in the last period move ratings by half the factor per half point, first ratings by 400 per half
  point, shared over the games.
- meeting: an added period in which pairs play up to `pair_limit` + 1 games: games counted; points conserved (2); bounds on
  the change (1).
- break: added periods without play: `decay` after `grace`, down to `floor`; a forfeit counts as play for its winner only.
- between: an added period before the last one leaves collected games worth what they were.
- raise (one period only): one starting rating moved; expected scores and first ratings follow, or not beyond 400.
- mirror (one period only): results and differences turned round; changes turn round, first ratings are rounded down.

An input gets at most 4 changes.

## What no allowed property catches, or only in part

- Halves rounded to even: only through `raise` and `results`, when the unrounded change moves by an odd whole number and
  a half occurs. No property says what a single half must become.
- The average rounded down, and the 400 limit and slope of the expected score, are tested exactly only on inputs with one
  period. On longer inputs only bounds and conserved totals speak about the expected score.
- The factor in the middle of a long input (peak or games crossing a limit there) shows only through the conserved total and
  the added last period.
- When exactly a player who was away before the added periods started to lose points: only bounds.
- An error that changes the middle periods but obeys all these relations needs the reference answer.

## Deviations

None from the brief. No wrong solutions were written or run. The stress script counted rounding halves by wrapping a
function of a right solution, without changing its results.

## Outside this folder

I opened, listed and searched nothing outside it. My session's own setup text, given before the brief, included the
repository's CLAUDE.md (general rules of the experiment and commands; no solutions, sets or truth inputs).
