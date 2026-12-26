# rating_update

Rounds used: 1 of 3. A rereading of the spec found nothing more to change. Both right solutions pass on all 40 seeds at all sizes. A
scratch script (`scratch/fuzz.py`) also ran them on 17,500 generated inputs and their changes, 2,500 of them at the spec's
limits (1 to 40 players, 0 to 24 periods, up to 100 games): no rejection, no input that isn't allowed, `data` never altered.

## Properties on one output (`check`)

- Kind 1: shape, keys, types, names; order of the list; rating and peak null together.
- Kind 1: games between the old number and that plus the games not forfeited.
- Kind 1: a first rating only with `min_games` games; nobody with that many is unrated; no rating is lost.
- Kind 1: peak at least the rating and at least the old peak.
- Kind 1: gain and loss of at most 0.9 times the largest possible factor per game, plus `decay` per period for a loss.
- Kind 1: without games, no fall below `floor`.
- Kind 2 (all rated at the start): the new games of all add up to an even number.
- Kind 2 (all rated, one factor for all): ratings keep their total, but for rounding and decay.

## Changes (`changes`, `compare`), up to 4 per input, picked at random

- `nothing`, kind 3: new order of players and games, swapped sides, forfeits with a winner who takes part anyway, games beyond
  `pair_limit`, games between two unrated players, periods of forfeits won by all, breaks of up to `grace`. Same answer.
- `break`, kind 3: everybody plays, then `grace` + 1 to 3 periods without play (or with a lost forfeit). Each costs `decay`, down to floor.
- `shift`, kind 3: ratings, peaks, `top` and `floor` moved together. The answer moves too.
- `result`, kind 3: another result in the last period. Only its two players change, by the factor (or half of it); a first
  rating moves by its share of 400 or 800.
- `last period`, one more period:
  - kind 3: everybody else stays as they were; games and peaks of the two who meet.
  - kind 1: a win moves the rating by 0.1 to 0.9 times the factor, a draw by at most 0.4 times, in the right direction.
  - kind 2: the changes of the two, each divided by the own factor, cancel but for rounding.
  - kind 3: a newcomer's games are the added rated games; the first peak is the first rating.
  - kind 1: a newcomer's rating is at least the smallest worth and at most the average.
  - kind 3: two added players draw with exactly half a point at stake: one gains 1, the other loses 1.

For the reviewer, the closest calls: the half point draws (they state two values, as the direct effect of the added games), the
loss in `break`, and the newcomer's upper bound (the average is worked out, but as a bound on one side only).

## What no allowed property catches, or only in part

- A first rating that is too low but not below the smallest worth: a lower bound at the average would pin the value. So the use of an
  opponent's later rating in place of the one at the time is caught only if it makes the rating too high.
- The exact change from an ordinary game, or an error that both players share, within the bounds above.
- Which factor applies to players who got their first rating during the input: the added games are only between players who had
  one at the start.
- `break` and the added periods need room below 24 periods, so long inputs or a large `grace` get fewer changes.

## Deviations

- None from the brief. No wrong solutions were written or run. `check.py` was read, as it is in the task folder, but not
  imported or copied.
- Seen outside this folder: nothing opened, listed or searched. The instructions I was started with included the repository's
  CLAUDE.md (the study's general rules, no solutions).
