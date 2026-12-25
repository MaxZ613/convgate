# Rating update

A club rates its players by their games. Ratings are updated once per period, from all games of that period together. This
page describes how the ratings after the last period follow from those before the first.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"players": [{"name": str, "rating": int or null, "peak": int or null, "games": int}, ...],
     "periods": [[{"a": str, "b": str, "winner": str or null, "forfeit": bool}, ...], ...],
     "min_games": int, "pair_limit": int, "new_until": int, "top": int,
     "grace": int, "decay": int, "floor": int}

| Field | Meaning |
|---|---|
| `rating` | the rating before the first period, or `null` if the player has none yet |
| `peak` | the highest rating the player has had so far, never below `rating`; `null` if `rating` is `null` |
| `games` | the number of rated games played so far; 0 if `rating` is `null` |
| `a`, `b` | the names of the two players of a game, always two different players from `players` |
| `winner` | the name of the winner, or `null` for a draw |
| `forfeit` | `true` if the loser didn't turn up; there is always a winner then |
| `min_games` | the number of rated games needed for a first rating |
| `pair_limit` | the number of rated games two players can have against each other in a period |
| `new_until` | the number of games at which a player stops being new |
| `top` | the rating that makes a top player |
| `grace`, `decay`, `floor` | the settings for players who don't play |

`periods` is in order of time, and so are the games in each period. Both may be empty. `players` is in no particular order,
and names are unique and made of 1 to 12 letters from `a` to `z`.

Sizes: 1 to 40 players, at most 24 periods with at most 100 games each. Ratings, `peak`, `top` and `floor` run from 0 to 4000
in the input, and `games` from 0 to 10,000. `min_games` and `pair_limit` run from 1 to 20, `new_until` from 0 to 100,
`grace` from 0 to 24 and `decay` from 0 to 200. Ratings that are worked out may leave the range of the input and may be
negative.

## Rated games

Forfeited games are not rated. Neither are games in which both players have no rating at the start of the period.

Of the remaining games between the same two players in a period, the first `pair_limit` are rated and the others are not.

## Players with a rating

All calculations for a period use the ratings at its start, for both players of a game.

For each rated game against an opponent who has a rating, a player scores 1000 points for a win, 500 for a draw and 0 for a
loss. The expected score is 500 points plus the player's rating minus the opponent's rating. A rating difference of more
than 400 in either direction counts as 400.

The scores minus the expected scores are added up over the player's games of the period. The rating changes by this sum
times the player's factor, divided by 1000. The change is rounded once, to the nearest whole number, and a half is rounded
away from zero.

The factor is

- 10 for a top player, whose peak at the start of the period is `top` or more;
- 40 for a new player, who has fewer than `new_until` games at the start of the period and is not a top player;
- 20 for everyone else.

Rated games against an opponent without a rating don't change a player's rating and are not added to the player's `games`.
All other rated games are added to `games` at the end of the period.

## Players without a rating

The rated games of a player without a rating are collected over the periods. Each is worth the opponent's rating at the
start of the period in which it was played, plus 400 for a win and minus 400 for a loss.

At the end of the first period after which at least `min_games` games are collected, the player gets a rating: the average
worth of all collected games, rounded down to a whole number. The collected games become the player's `games`. The rating
is used from the next period on.

## Periods without play

A player takes part in a period by playing at least one game in it, rated or not. A forfeited game counts as played for its
winner, but not for its loser.

A player with a rating who doesn't take part for more than `grace` periods in a row loses `decay` points in each period after
the first `grace` of that row. The loss stops at `floor`, and a rating that is already at or below `floor` doesn't change.
Periods before the first one in `periods`, and those before a player had a rating, are not counted.

## Peak

A player's peak is raised at the end of a period if the new rating is higher. The first peak of a player who gets a rating
is that rating.

## Output

A list with one entry per player:

    {"name": str, "rating": int or null, "peak": int or null, "games": int}

- Players with a rating come first, highest rating first. Players with the same rating are ordered by `games`, fewest first,
  and then by name in alphabetical order.
- Players without a rating follow, in alphabetical order. Their `rating` and `peak` are `null`, and their `games` is the
  number of games collected so far.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
