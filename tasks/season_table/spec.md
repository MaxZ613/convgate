# Season table

A season is a series of events. The season table turns the finishing places of all events into points, keeps each
player's best results and ranks the players.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"events": [{"day": "YYYY-MM-DD", "results": [{"player": str, "place": int or null}, ...]}, ...],
     "points": [int, ...], "best": int, "half_until": "YYYY-MM-DD", "min_starts": int}

| Field | Meaning |
|---|---|
| `day` | the day of the event; no two events share a day |
| `player` | the player's name, made of the letters `a` to `z`; at most once per event |
| `place` | the finishing place, or `null` if the player was disqualified |
| `points` | the points for places 1, 2, 3 and so on; none is higher than the one before it |
| `best` | the number of results to count |
| `half_until` | the cut-off day of the early season |
| `min_starts` | the number of starts that ranking asks for |

`events` and `results` are in no particular order. `events` may be empty, and so may `results`.

Tied players have the same place, and the places after them are skipped: two players tied for second place both have a
`place` of 2, and the next player has 4. Disqualified players don't take up a place, so the places in the input are
already those of the remaining players.

Sizes: at most 30 events with at most 30 results each, 1 to 30 entries in `points`, each from 0 to 1000, `best` from 1 to
30, `min_starts` from 0 to 30. Days are real calendar dates in the years 2000 to 2099. Names have 1 to 12 letters.

## Points for a result

A place earns the points listed for it in `points`. Places beyond the end of the list earn 0.

Tied players share the points of the places they take up together: those points are added and divided by the number of
tied players, and each gets the result, rounded down to a whole number.

Results from the early season, up to and including `half_until`, are worth half: the points a player got for the event are
divided by 2 and rounded up to a whole number.

A disqualified player gets 0 points for the event.

## Results that count

Of each player's results, `best` count, or all of them if there are fewer. The others are dropped.

The exception is a disqualification, which is never dropped, even if a player has more than `best` of them. It uses up
one of the `best` results. What is left of `best` after the disqualifications goes to the player's other results with the
most points. Between results with equal points, the one from the later day counts first.

A player's season points are the sum of the points of the results that count.

## Ranking

Every player with at least one result is in the table. Each result is a start, whether it counts, is dropped or is a
disqualification. Players with fewer than `min_starts` starts are not ranked.

Ranked players are ordered by season points, highest first. Players with equal season points are separated by:

1. the number of first places among the results that count, more first; a shared first place is a first place;
2. the points of all their results added up, dropped results included, more first.

Players who are still equal share a rank, and the ranks after them are skipped: 1, 2, 2, 4.

## Output

A list with one entry per player:

    {"rank": int or null, "player": str, "points": int, "starts": int, "dropped": ["YYYY-MM-DD", ...]}

- Ranked players come first, by rank. Players who share a rank are in alphabetical order.
- Players who are not ranked follow, all in alphabetical order. Their `rank` is `null`, and the other fields are filled in
  as for anyone else.
- `points` is the player's season points.
- `dropped` holds the days of the player's dropped results, earliest first.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
